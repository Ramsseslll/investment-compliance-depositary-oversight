# Control methodology

**Review date:** 30 November 2026  
**Currency:** PLN  
**Data:** Illustrative fund and custody records supplied with the repository.

## 1. Portfolio rules

Fund parameters are held in `data/funds.csv`. Each fund has a NAV basis, issuer concentration threshold, permitted asset classes, maximum quote age and cash reconciliation tolerance. All concentration thresholds in the project are explicit fund mandate parameters.

For every holding, the engine calculates `market_value = quantity × price` and accumulates the values by `(fund_id, issuer)`. Issuer weight is `issuer_market_value / fund_nav`; a weight above the recorded limit opens a review item.

The check uses issuer names already mapped in the holdings source. It does not derive company-group hierarchies from external datasets.

## 2. Source record checks

The holding extract supplies instrument class, ISIN, security identifier, quantity, price and quote date. The reviewer checks permitted asset classes, missing identifiers and quote age in calendar days measured from the review date. The ISIN check verifies field completeness, not the check digit.

## 3. Custody positions

Fund-accounting quantities and custody quantities are keyed by fund ID and internal security ID. An absent record, unexpected custody-only record or different quantity is entered in the exceptions register. Each break retains the security reference and a next review action.

## 4. Cash reconciliation

The cash ledger uses two sources: `FA` and `CUSTODY`. For each fund and account, it sums entries with settlement dates on or before the review date. The difference is `FA balance − custody balance`. A missing source is handled separately from a zero balance. Differences above the fund's recorded tolerance are flagged.

The source data also contain transaction references, allowing the reader to compare lines for a flagged cash account.

## 5. NAV source consistency

The project records a simple portfolio-value reconciliation: holdings market value plus recorded FA cash must equal the supplied NAV basis. The supplied datasets do not require additional accrual, receivable or payable entries. A separate fund-accounting model would be needed for more complete NAV composition.

## 6. Independent calculations and controls

- Excel: `SUMIFS`, `COUNTIFS`, arithmetic and conditional checks.
- Python: `csv`, `Decimal`, `datetime`, issuer grouping and source matching.
- Source validation: duplicate record keys, unknown funds and future-dated prices are rejected or isolated by date.
- Testing: edge cases include missing records, duplicated keys, issuer grouping, cash tolerance and settlement cut-off.

## Public references

These sources explain the oversight and reconciliation setting. They are **not** treated as direct replacements for the mandate parameters in this project.

1. European Securities and Markets Authority, **UCITS Directive, Article 22**: cash flow monitoring, safekeeping and oversight functions. https://www.esma.europa.eu/publications-and-data/interactive-single-rulebook/ucits/article-22
2. European Securities and Markets Authority, **UCITS Directive, Article 52**: issuer-related investment limits and exceptions. https://www.esma.europa.eu/publications-and-data/interactive-single-rulebook/ucits/article-52
3. European Commission / EUR-Lex, **Delegated Regulation (EU) 2016/438**: depositary checks, cash monitoring and reconciliations. https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX%3A32016R0438
4. Microsoft Support, **SUMIFS**: summing values across multiple criteria. https://support.microsoft.com/en-gb/excel/functions/sumifs-function

*The outputs are control-review findings based on the stated inputs; they remain open pending investigation.*
