# ASIN Business Metrics Query

Use `factEntity: "asin"` to get ASIN-level business metrics (TotalSalesAmount, TACOS, Sessions, etc.) alongside standard ad metrics.

⚠️ **`TACOS` here is an ASIN-grain TACOS: its numerator is SP + SD spend only.** SB has no ASIN to attribute to, so the spend is short a whole ad type while `TotalSalesAmount` still counts every sale. It understates by roughly the brand's SB share and is not comparable with a store-level TACOS or target. Say which grain the figure is, and give the store-level TACOS alongside when the question is about total ad cost. Details and a worked measurement: [`field-reference.md`](field-reference.md).

```json
{
  "profileIds": ["4404871489220462"],
  "factEntity": "asin",
  "dateStart": "2026-06-01",
  "dateEnd": "2026-06-30",
  "metrics": ["Spend", "Sales", "ACOS", "TotalSalesAmount", "OrderCount", "TACOS"],
  "select": ["asin.asin_", "asin.parent_asin_", "asin.asinTitle_"],
  "orderBy": [{"field": "TotalSalesAmount", "direction": "DESC"}],
  "pageSize": 20,
  "userContext": "Top 20 ASINs by total sales, with ad spend/ACOS and TACOS"
}
```

Notes:
- `TotalSalesAmount`, `OrderCount`, `TACOS`, and the rest of the ASIN business-metrics block (`Sessions`, `BuyBoxPercentage`, `OrganicSales`, etc.) are **only valid on the `asin` fact entity** — requesting them on `campaign`/`adGroup`/etc returns an error.
- `TACOS` is pre-scaled ×100 just like `ACOS` — append `%` when presenting it, don't re-scale. (Earlier revisions of this file said its scale was unconfirmed and told you to relay the bare number; that was wrong.)
- If querying multiple profiles, `asin.asinPrice_` (if selected) stays local currency even though other monetary metrics convert to USD.
