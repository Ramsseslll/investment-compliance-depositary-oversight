"""Deterministic investment mandate and custody record checks.

Reads independent portfolio and statement extracts, then writes a dated
exception register and concise control summary. Python standard library only.
"""
from __future__ import annotations

import argparse
import csv
from collections import defaultdict, Counter
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

CATEGORIES = (
    "Issuer limit", "Asset eligibility", "Missing identifier", "Stale price",
    "Position difference", "Unmatched custody position", "Cash difference",
    "Missing custody account", "NAV source check",
)


def amount(x: str | int | float | Decimal) -> Decimal:
    try:
        return Decimal(str(x))
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"Invalid numeric amount: {x!r}") from exc


def rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def load_case(root: Path) -> dict:
    root = Path(root)
    files = {
        "funds": "funds.csv",
        "holdings": "holdings.csv",
        "custody": "custody_positions.csv",
        "cash": "cash_ledger.csv",
    }
    return {key: rows(root / filename) for key, filename in files.items()}


def _index_unique(records, cols, name):
    result = {}
    for r in records:
        key = tuple(r[c].strip() for c in cols)
        if key in result:
            raise ValueError(f"Duplicate {name} key: {key}")
        result[key] = r
    return result


def review(case: dict, as_of: date = date(2026, 11, 30)) -> tuple[list[dict], list[dict]]:
    """Return exception records and per-fund totals. No side effects."""
    funds = _index_unique(case["funds"], ["fund_id"], "fund")
    holdings = _index_unique(case["holdings"], ["fund_id", "security_id"], "holding")
    custody = _index_unique(case["custody"], ["fund_id", "security_id"], "custody")
    _index_unique(case["cash"], ["fund_id", "account_id", "source", "entry_id"], "cash entry")
    for name, records in (("holdings", case["holdings"]), ("custody", case["custody"]), ("cash", case["cash"])):
        for rec in records:
            if (rec["fund_id"],) not in funds:
                raise ValueError(f"Unknown fund in {name}: {rec['fund_id']}")

    issues = []

    def flag(fid, category, item, expected, actual, difference, follow_up):
        issues.append({
            "issue_id": "", "as_of": as_of.isoformat(), "fund_id": fid,
            "category": category, "item": item, "expected": str(expected),
            "observed": str(actual), "difference": str(difference),
            "status": "Open", "follow_up": follow_up,
        })

    issuer_values = defaultdict(lambda: Decimal("0"))
    holdings_value = defaultdict(lambda: Decimal("0"))
    issuer_names = defaultdict(set)
    for (fid, sid), h in holdings.items():
        f = funds[(fid,)]
        value = amount(h["quantity"]) * amount(h["price_pln"])
        if value < 0:
            raise ValueError(f"Negative holding market value: {fid}/{sid}")
        issuer_values[(fid, h["issuer"].strip())] += value
        issuer_names[fid].add(h["issuer"].strip())
        holdings_value[fid] += value
        permitted = {x.strip() for x in f["allowed_asset_classes"].split("|")}
        if h["asset_class"].strip() not in permitted:
            flag(fid, "Asset eligibility", sid, " / ".join(sorted(permitted)), h["asset_class"], "—",
                 "Confirm the fund mandate and investigate instrument classification.")
        if not h["isin"].strip():
            flag(fid, "Missing identifier", sid, "ISIN present", "Blank", "—",
                 "Request and validate the missing instrument identifier.")
        age = (as_of - date.fromisoformat(h["price_date"])).days
        if age > int(f["max_price_age_days"]):
            flag(fid, "Stale price", sid, f"At most {f['max_price_age_days']} days",
                 f"{age} days", age - int(f["max_price_age_days"]),
                 "Check the latest independent price and valuation date.")
        if age < 0:
            raise ValueError(f"Price date later than as-of date: {fid}/{sid}")

    for (fid, issuer), value in sorted(issuer_values.items()):
        f = funds[(fid,)]
        nav = amount(f["nav_pln"])
        if nav <= 0:
            raise ValueError(f"NAV must be positive: {fid}")
        weight = value / nav
        limit = amount(f["max_issuer_weight"])
        if weight > limit:
            flag(fid, "Issuer limit", issuer, f"{limit:.1%} of NAV",
                 f"{weight:.2%} of NAV", f"{(weight-limit):.2%}",
                 "Confirm issuer grouping, mandate threshold and reported exposure.")

    for (fid, sid), h in holdings.items():
        c = custody.get((fid, sid))
        if c is None:
            flag(fid, "Position difference", sid, h["quantity"], "Missing custody record", h["quantity"],
                 "Locate the custody position and verify trade settlement.")
        elif amount(h["quantity"]) != amount(c["custody_quantity"]):
            delta = amount(h["quantity"]) - amount(c["custody_quantity"])
            flag(fid, "Position difference", sid, h["quantity"], c["custody_quantity"], delta,
                 "Compare transaction history and settlement cut-off dates.")

    for fid, sid in custody:
        if (fid, sid) not in holdings:
            flag(fid, "Unmatched custody position", sid, "Fund accounting record", "Custody only", "—",
                 "Request booking evidence and identify the position owner.")

    cash_totals = defaultdict(lambda: Decimal("0"))
    cash_seen = set()
    cash_accounts = set()
    for e in case["cash"]:
        fid, account, source = e["fund_id"], e["account_id"], e["source"]
        if source not in {"FA", "CUSTODY"}:
            raise ValueError(f"Unknown source: {source}")
        amt = amount(e["amount_pln"])
        if date.fromisoformat(e["settlement_date"]) > as_of:
            continue  # cut-off: exclude future-settling cash movements
        cash_totals[(fid, account, source)] += amt
        cash_seen.add((fid, account, source))
        cash_accounts.add((fid, account))

    for fid, account in sorted(cash_accounts):
        f = funds[(fid,)]
        fa_key = (fid, account, "FA")
        cu_key = (fid, account, "CUSTODY")
        if fa_key not in cash_seen:
            flag(fid, "Cash difference", account, "FA cash record", "Custody only", "—",
                 "Locate the cash account in fund accounting records.")
        elif cu_key not in cash_seen:
            flag(fid, "Missing custody account", account, cash_totals[fa_key], "No custody statement", "—",
                 "Request the missing independent cash statement.")
        else:
            gap = cash_totals[fa_key] - cash_totals[cu_key]
            if abs(gap) > amount(f["cash_tolerance_pln"]):
                flag(fid, "Cash difference", account, cash_totals[fa_key], cash_totals[cu_key], gap,
                     "Match cash entries by reference, amount and settlement date.")

    fund_summaries = []
    for (fid,), f in funds.items():
        cash_fa = sum((v for (kfid, acct, source), v in cash_totals.items()
                       if kfid == fid and source == "FA"), Decimal("0"))
        nav = amount(f["nav_pln"])
        tie = (holdings_value[fid] + cash_fa) - nav
        if abs(tie) > Decimal("0.01"):
            flag(fid, "NAV source check", "NAV basis", nav, holdings_value[fid]+cash_fa, tie,
                 "Reconcile positions and cash against the fund NAV basis.")
        fund_summaries.append({
            "fund_id": fid, "fund_name": f["fund_name"],
            "nav_pln": f"{nav:.2f}", "holdings_pln": f"{holdings_value[fid]:.2f}",
            "cash_fa_pln": f"{cash_fa:.2f}", "nav_tie_difference_pln": f"{tie:.2f}",
            "issuer_groups": str(len(issuer_names[fid])), "exceptions": "0",
        })
    final_counts = Counter(i["fund_id"] for i in issues)
    for row in fund_summaries:
        row["exceptions"] = str(final_counts[row["fund_id"]])
    for n, issue in enumerate(issues, start=1):
        issue["issue_id"] = f"OPS-{n:03}"
    return issues, fund_summaries


def write_outputs(root: Path, issues: list[dict], funds: list[dict], as_of: date):
    out = Path(root) / "reports"
    out.mkdir(parents=True, exist_ok=True)
    for filename, records, cols in (
        ("exception_register.csv", issues,
         ["issue_id","as_of","fund_id","category","item","expected","observed","difference","status","follow_up"]),
        ("fund_control_summary.csv", funds,
         ["fund_id","fund_name","nav_pln","holdings_pln","cash_fa_pln","nav_tie_difference_pln","issuer_groups","exceptions"]),
    ):
        with (out / filename).open("w", newline="", encoding="utf-8") as handle:
            w = csv.DictWriter(handle, fieldnames=cols)
            w.writeheader(); w.writerows(records)
    c = Counter(x["category"] for x in issues)
    content = [
        "# Investment Control Review | " + as_of.strftime("%d %B %Y"),
        "", "## Portfolio overview", "",
        "| Fund | Portfolio value (PLN) | Cash (PLN) | NAV basis (PLN) | Open items |",
        "|---|---:|---:|---:|---:|",
    ]
    for f in funds:
        content.append(f"| {f['fund_name']} | {amount(f['holdings_pln']):,.0f} | {amount(f['cash_fa_pln']):,.0f} | {amount(f['nav_pln']):,.0f} | {f['exceptions']} |")
    content += ["", "## Open control items", "",
                f"**{len(issues)} items** identified for investigation across {len(funds)} fund records.", "",
                "| Control | Count |", "|---|---:|"]
    for cat in CATEGORIES:
        if c[cat]:
            content.append(f"| {cat} | {c[cat]} |")
    content += ["", "The exception register records the source figures, check result and next review action.",
                f"{len(issues)} items remain open for review, with the supporting figures and next action recorded in the register." if issues else "No open exception items were identified in this review.",
                "", "## Method", "",
                "Issuer exposure is grouped by fund and issuer and divided by the recorded fund NAV.",
                "Eligibility and price-age tests follow the fund-level controls in `data/funds.csv`.",
                "Custody positions are compared by fund and security ID; cash figures are netted",
                "from dated fund-accounting and custody statements up to the review cut-off.",
                "", "Data in this repository are illustrative and supplied with the project.", ""]
    (out / "control_report.md").write_text("\n".join(content), encoding="utf-8")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run investment oversight controls")
    parser.add_argument("--project", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--as-of", type=date.fromisoformat, default=date(2026,11,30))
    args = parser.parse_args(argv)
    issues, funds = review(load_case(args.project / "data"), args.as_of)
    write_outputs(args.project, issues, funds, args.as_of)
    print(f"Checked {len(funds)} funds. Open exceptions: {len(issues)}")
    for f in funds:
        print(f"  {f['fund_id']}: {f['exceptions']} items; NAV tie {f['nav_tie_difference_pln']} PLN")


if __name__ == "__main__":
    main()
