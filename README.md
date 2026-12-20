# Investment Compliance & Depositary Oversight

## Quick start — GUI and terminal

**Local interactive dashboard** (Python 3.11+ recommended):

```bash
python -m pip install -r requirements-gui.txt
python gui_app.py
```

The interface opens in your browser at `http://127.0.0.1:7860`. Select **Run analysis**, then inspect tables and reports or download available exports. The terminal-only workflow is preserved:

```bash
python -m src.controls --as-of 2026-11-30
```

**Important:** Original workbook and presentation deliverables are fixed illustrative scenarios, not live reconciled ledgers. Re-running the Python analysis refreshes the applicable text/CSV/JSON outputs; it does not re-author Excel, PDF, DOCX or PowerPoint. See [GUI instructions](README_GUI.md) and [quality/review notes](docs/release_quality.md) for precise file behaviour.

**Investment monitoring and reconciliation controls in Excel and Python.**

This project combines portfolio holdings, fund mandate parameters and independent custody records into a single control review. It checks issuer concentration, asset eligibility, valuation dates, instrument identifiers, cash movements and security positions. Findings are collected in a traceable exception register with supporting figures and follow-up actions.

![Investment oversight workbook](reports/overview_preview.png)

## Review snapshot · 30 November 2026

| Fund | NAV basis (PLN) | Open control items |
|---|---:|---:|
| Baltic Equity Strategy | 1,115,000 | 4 |
| Core Income Fund | 1,240,000 | 2 |
| Multi-Asset Fund | 870,000 | 3 |
| **Total** | **3,225,000** | **9** |

The review identifies two issuer-concentration exceptions, an asset-class exception, missing reference data, an outdated price, two position-reconciliation items and two cash-reconciliation items. The detailed findings are available in [`reports/exception_register.csv`](reports/exception_register.csv).

## Explore the workbook

Open **[`workbook/investment_compliance_oversight.xlsx`](workbook/investment_compliance_oversight.xlsx)**. It contains:

| Tab | What it shows |
|---|---|
| `Overview` | Fund-level NAV figures, review status and item counts |
| `Fund_Rules` | NAV basis, issuer limits, permitted asset classes and review thresholds |
| `Holdings` | Security records, valuations, identifiers, price age and asset-class checks |
| `Issuer_Checks` | Issuer-level exposures using `SUMIFS` and mandate-limit comparisons |
| `Cash_Ledger` / `Cash_Checks` | Cash entries by source and the reconciled account totals |
| `Custody_Positions` / `Position_Checks` | Independently reported holdings and quantity differences |
| `Exceptions` | Issue-by-issue findings and next review actions |
| `Method` | Control steps and source references |

![Issuer concentration worksheet](reports/issuer_preview.png)

## Run the controls

Requires **Python 3.10 or later**. No third-party Python packages are needed for the controls or tests.

From the repository root:

```bash
python -m src.controls --project .
python -m unittest discover -s tests -v
```

The control run updates three output files:

- [`reports/exception_register.csv`](reports/exception_register.csv): itemized findings.
- [`reports/fund_control_summary.csv`](reports/fund_control_summary.csv): fund-level totals and source checks.
- [`reports/control_report.md`](reports/control_report.md): concise review narrative.

All results can be reproduced from the inputs in `data/`. The Excel workbook provides formula-based checks alongside the independently calculated Python outputs.

## How the checks work

**Issuer exposure.** Positions are grouped by issuer within each fund. Market value is divided by the fund NAV basis and compared with that fund's recorded limit. Multiple securities from one issuer are combined.

**Holdings quality.** The controls check whether each security class appears in the fund's permitted list, whether an ISIN is supplied, and whether the price falls inside the specified age window.

**Cash and positions.** Security quantities are compared by fund and internal security ID. Dated cash ledger movements are aggregated separately for fund accounting and custody, then reconciled by cash account and a recorded tolerance.

**Exception follow-up.** Each finding retains the original figures and a proposed review action. Items remain open until investigated.

The portfolio records, security identifiers and statement extracts are illustrative; review limits are defined as inputs in `data/funds.csv`. The approach is informed by the depositary oversight and record-checking principles noted in [`docs/methodology.md`](docs/methodology.md).

## Repository structure

```text
investment-compliance-depositary-oversight/
├── README.md
├── workbook/
│   └── investment_compliance_oversight.xlsx
├── data/
│   ├── funds.csv
│   ├── holdings.csv
│   ├── custody_positions.csv
│   └── cash_ledger.csv
├── src/
│   └── controls.py
├── tests/
│   └── test_controls.py
├── reports/
│   ├── control_report.md
│   ├── exception_register.csv
│   ├── fund_control_summary.csv
│   └── *_preview.png
└── docs/
    └── methodology.md
```

## Suggested review sequence

Start with the fund-level overview, examine the two issuer-limit exceptions in `Issuer_Checks`, then compare the accounting and custody records. Use the exception register to trace the differences back to their source rows.

## Interactive dashboard

Run the Python analysis with a local browser interface:

```bash
python -m pip install -r requirements-gui.txt
python gui_app.py
```

Full setup and usage: [README_GUI.md](README_GUI.md).
