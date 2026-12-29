<!-- Split out of field-reference.md, which keeps the entity list and an index of these files. -->
# Field Reference — `get_entity_metadata` - `asin` fields

Index and the cross-entity rules (currency, money types, which field to answer with): [field-reference.md](field-reference.md).

## asin (ASIN product info)

**BSR category**: `asinBsrCategoryId` / `asinBsrCategoryName` identify the category corresponding to `asinBsr`; `parentAsinBsrCategoryId` / `parentAsinBsrCategoryName` describe the parent's BSR. These are returned fields only (no filtering or sorting). The ID may be present while the name is unavailable. Names come from the latest ASIN-INFO event for the same profile and ASIN, using the product-analysis category rules (bsr_info first, legacy single-category fallback), and must match the BSR category ID. When that event has no name for the ID, the name is filled from another ASIN's event in the **same profile** that carries the same category ID (never across profiles); a name already present is not overwritten. If no name is found the name field is omitted and `meta.hint` reports the row counts (child and parent separately); leave the name empty and do not substitute another category's name. The hint does not say why the name is missing. Rows with no BSR category ID and an `asinBsr` of 0 or empty are counted in a separate hint line: the product catalog has no BSR category for them. When the query filters by `asin` and the first page has no next page, requested ASINs that were not returned are listed (at most 10); deleted products are excluded by default, so look them up with `asinIsDelete=1`. This check compares ASINs only, not profiles. BSR ranks, IDs, filtering and sorting retain the broad-table semantics; no other category name is substituted. These fields do not represent a complete browse-category tree. `asinCategoryInfo` / `parentAsinCategoryInfo` remain raw JSON **array strings**, potentially empty or containing empty entries; do not treat them as objects with a `.category_id` property or infer that an empty value means the ASIN has no category.

Single query returns **child ASIN + parent ASIN + product line info nested together**. By default only returns non-deleted ASINs (`asinIsDelete=0`).

**Child ASIN fields**: `profileId`, `asin`, `sku`, `parentAsin` (aka virtual_parent_asin), `asinTitle`, `asinBrand`, `asinOpenDate` (SP go-live date), `asinCategoryInfo` (JSON), `asinBsr`, `asinPrice`, `asinInventoryStatus`, `asinSpEligibilityStatus`, `asinSbEligibilityStatus`, `asinSdEligibilityStatus`

**Parent ASIN fields**: `parentAsinTitle`, `parentAsinBrand`, `parentAsinPrice`, `parentAsinBsr`, `parentAsinInventoryStatus`, `parentAsinOpenDate`, `parentAsinCategoryInfo`, `parentAsinSpEligibilityStatus`, `parentAsinSbEligibilityStatus`, `parentAsinSdEligibilityStatus`

**Inventory & available-days fields**: `asinFbaQuantity` (fulfillable), `asinFbmQuantity` (merchant-fulfilled), `asinInventoryDetail` (breakdown object), `asinDayAvailability7` / `14` / `30` / `60` / `90`

The parent dimension mirrors all of these: `parentAsinFbaQuantity`, `parentAsinFbmQuantity`, `parentAsinInventoryDetail`, `parentAsinDayAvailability7` / `14` / `30` / `60` / `90`. Every parent figure is **summed from its child ASINs** — the parent row itself carries no inventory.

⚠️ **Parent available-days is NOT the average of its children's.** The numerator is the summed stock of all child ASINs; the denominator is the **sum of each child's daily sales rate** (`Σ if(daysᵢ > 0, unitsᵢ / daysᵢ, 0)`), not "summed units ÷ a shared day count" — each child has its own number of selling days, so summing first and dividing once would be wrong. Parent therefore computes `floor(summedStock / summedDailyRate)` while a child computes `floor(stock × days / units)`. This matches the report-side `availableDaysAgg` exactly. Example: a parent with 4 children holding 100/100/100/117 units, each selling 3/day, yields `floor(417 / 12) = 34`, while the children individually read 33/33/33/39.

⚠️ Only returned for **Seller profiles with SP-API authorization** — the same rule the product list page applies. Vendor profiles and unauthorized profiles omit this whole group, and `meta.hint` names those profileIds.

⚠️ **A missing field is not zero stock.** Key absent = the profile cannot provide SP-API inventory data. Key present with value `0` = the stock really is zero. Never report a missing field as out-of-stock.

`asinInventoryDetail` shape (each node with children carries its own `total`; the outermost `total` is the overall figure):

```json
{
  "inbound":       { "inboundQuantity": 50, "inboundWorkingQuantity": 10,
                     "inboundShippedQuantity": 30, "inboundReceivingQuantity": 10 },
  "reserved":      { "reservedQuantity": 15, "pendingCustomerOrderQuantity": 8,
                     "pendingTransshipmentQuantity": 5, "fcProcessingQuantity": 2 },
  "totalResearchingQuantity": 3,
  "unfulfillable": { "totalUnfulfillableQuantity": 4, "customerDamagedQuantity": 1,
                     "warehouseDamagedQuantity": 1, "distributorDamagedQuantity": 0,
                     "carrierDamagedQuantity": 0, "defectiveQuantity": 1, "expiredQuantity": 1 },
  "total": 189
}
```

Field names follow the `InventoryDetailField` enum and map one-to-one onto the front-end `FBA_INVENTORY_TREE`, so MCP output can be cross-checked against list-page exports and reports. The product's own labels for each node - use these when you show the breakdown to a user:

| Node | English | 中文 | 日本語 |
|---|---|---|---|
| (top-level `asinFbaQuantity`) | Available | 可售 | 販売可能 |
| `inbound.inboundQuantity` | Inbound | 入库 | 入庫中 |
| `inbound.inboundWorkingQuantity` | Working | 处理中 | 処理中 |
| `inbound.inboundShippedQuantity` | Shipped | 已发货 | 出荷済み |
| `inbound.inboundReceivingQuantity` | Receiving | 正在接收 | 受領中 |
| `reserved.reservedQuantity` | Reserved | 预留 | 引当済み |
| `reserved.pendingCustomerOrderQuantity` | Customer orders | 买家订单 | 顧客注文 |
| `reserved.pendingTransshipmentQuantity` | FC transfer | 运营中心转运 | FC間移動 |
| `reserved.fcProcessingQuantity` | FC processing | 运营中心处理 | FC処理中 |
| `totalResearchingQuantity` | Researching | 调查中 | 調査中 |
| `unfulfillable.totalUnfulfillableQuantity` | Unfulfillable | 不可售 | 販売不可 |
| `unfulfillable.customerDamagedQuantity` | Customer damaged | 因买家导致的残损 | 顧客による破損 |
| `unfulfillable.warehouseDamagedQuantity` | Warehouse damaged | 在库房出现残损 | 倉庫による破損 |
| `unfulfillable.distributorDamagedQuantity` | Distributor damaged | 因分销商导致的残损 | 販売者・ベンダー・ディストリビューターによる破損 |
| `unfulfillable.carrierDamagedQuantity` | Carrier damaged | 因承运人导致的残损 | 配送業者による破損 |
| `unfulfillable.defectiveQuantity` | Defective | 存在瑕疵 | 不良品 |
| `unfulfillable.expiredQuantity` | Expired | 已过期 | 期限切れ |

`inboundQuantity` is a **computed** subtotal (working + shipped + receiving), not a field Amazon returns. `Researching` never lasts more than 60 days, by Amazon's own rule - a non-zero value there is temporary, not stuck. Within each node the **first key is that node's subtotal** (e.g. `inbound.inboundQuantity`) and the rest are its constituents. Fulfillable stock is not repeated here — see the top-level `asinFbaQuantity`.

The outer `total` = fulfillable + inbound + reserved + unfulfillable, **excluding `totalResearchingQuantity`** (per SP-API, `totalQuantity` excludes `researchingQuantity`), matching the product list page. Only first-level nodes are summed — children are the constituents of their subtotal, so adding them again would double-count.

`asinDayAvailability*` = `floor(inventory(fba + reserved) × selling-days-in-window / units-sold-in-window)`, same implementation as the product list page. Its product name is **Product available days (Based on units over the past N days)** / **商品可售天数(基于过去 N 天销量)** / **商品販売可能日数(過去N日間の販売数に基づく)** - the stock in the numerator is deliberately fulfillable **plus** reserved, matching the rule-based-automation definition of "inventory". The look-back window is `[today-N, today-1]` (**excludes today**, since the current day's report is incomplete and marketplaces differ by timezone) and does not follow any date filter in the request. **N is the number of days that actually counted, not the nominal window.** A day drops out of the denominator whether it had no sales or no report at all - so a 7-day window with sales on 3 days divides by 3, and a 7-day window missing two days of reports divides by 5. Zero-sales days therefore never dilute the daily average, and the figure can look healthier than a naive stock/7-day-rate calculation would suggest. Say which window you used when you report it.

- **`null` when there were no sales in the window** (cannot be projected) — this differs from `0` (stock really is zero).
- It is an **ASIN-level** metric (the sales data has no SKU dimension), so SKU rows of the same ASIN repeat the same value, whereas the inventory fields are per SKU.

**Product line fields** (nested array `productLines`, one ASIN may belong to multiple product lines): `productLineParentId`, `productLineParentName`, `productLineChildId` (null = directly attached to parent line, no sub-tag), `productLineChildName`, `productLineCreator` (the **parent** line's creator user id, as a string - not the child's), plus the creator and updater of both lines: `productLineParentCreatorId` / `productLineParentCreatorName`, `productLineParentUpdaterId` / `productLineParentUpdaterName`, `productLineChildCreatorId` / `productLineChildCreatorName`, `productLineChildUpdaterId` / `productLineChildUpdaterName` (names are `email(display name)` and are left out when the user service cannot resolve them; the child ones are left out when the ASIN hangs directly on the parent line). For the product lines of an ASIN in the shops you pass, read them here. To list the product lines themselves, or to look up the product lines of specific ASINs across shops, use `query_product_lines` (see `sparkx-manage-product-lines`).

**Currency**: `asinPrice`/`parentAsinPrice` behave differently for single vs multi-profile queries:

| Scenario | Outer `currency` | Per-row `currency` field | Notes |
|---|---|---|---|
| Single profile | the store's code, **or `USD` if the resolver's lookup failed** | **may also be present** | `asinPrice`/`parentAsinPrice` in local currency either way — a `USD` label here is not a conversion |
| Multi profile | **not present** | present **only when the row has one** (key omitted, not `null`) | Product pricing is not FX-converted. Same rule as the AdsList entities, except those always emit the key and may set it to `null` |

Multi-profile example:
```json
{
  "isError": false,
  "toolName": "get_entity_metadata",
  "data": {
    "rows": [
      {"asin": "B0XX", "asinPrice": 29.99, "currency": "USD", "profileId": "111"},
      {"asin": "B0YY", "asinPrice": 2980, "currency": "JPY", "profileId": "222"}
    ],
    "rowCount": 2
  },
  "meta": {"effectiveProfileIds": ["111", "222"], "hint": "Limit conclusions to this query's scope. Missing fields are not zero, and empty results do not prove that no matching business data exists. Do not present partial or paginated results as complete. Distinguish returned facts from analytical inferences; state limitations or query further when evidence is insufficient."}
}
```
Multi-profile does not mean USD here — check each row's `currency` field individually. `asin` was the first entity to behave this way; every AdsList entity now does.

**Filterable fields**:

| Field | Type | Op | Example |
|---|---|---|---|
| asin | string/array | `in` | `{"asin": {"in": ["B0XX", "B0YY"]}}` |
| parentAsin | string/array | `in` | `{"parentAsin": {"in": ["B0PARENT1"]}}` |
| sku | string/array | `in` | `{"sku": {"in": ["SKU001", "SKU002"]}}` |
| asinBrand | string | `like` / `=` | `{"asinBrand": {"like": "%Samsung%"}}` |
| asinTitle | string | `like` | `{"asinTitle": {"like": "%wireless%"}}` |
| asinBsr | number | `>=`, `<=` | `{"asinBsr": {">=": 1, "<=": 1000}}` |
| asinPrice | number | `>=`, `<=` | `{"asinPrice": {">=": 10.0, "<=": 50.0}}`. **`0` means unpopulated, not free** — treat it as null, never report it as the product's price, and remember a `>=` filter silently drops every such row |
| asinInventoryStatus | string/array | `in` | `{"asinInventoryStatus": {"in": ["IN_STOCK"]}}` |
| asinSpEligibilityStatus / asinSbEligibilityStatus / asinSdEligibilityStatus | string | `=` | `{"asinSpEligibilityStatus": "ELIGIBLE"}` |
| asinIsDelete | number | `=` | `{"asinIsDelete": 1}` (to see deleted ones) |
| asinFbaQuantity | number | `>=`, `<=` | `{"asinFbaQuantity": {">=": 10, "<=": 500}}` |
| asinFbmQuantity | number | `>=`, `<=` | `{"asinFbmQuantity": {">=": 10, "<=": 500}}` |
| asinDayAvailability7 / 14 / 30 / 60 / 90 | number | `>=`, `<=` | `{"asinDayAvailability30": {"<=": 14}}` — 14 days of cover or less (restock risk) |
| productLineParentId / productLineChildId | number/array | `in` | `{"productLineParentId": {"in": [101, 102]}}` |
| productLineParentName | string | `like` / `=` | — |

⚠️ Available-days filtering takes **one window per call**: the five windows share the same downstream parameter, so if several are given only the smallest window (most sensitive to sales pace) is applied and the rest are ignored.

⚠️ Inventory-based filters need inventory data. If every profile in the request is a Vendor or unauthorized profile, such a filter returns an empty result rather than silently dropping the condition and returning a page of seemingly-matching rows.

⚠️ Numeric range fields (`asinBsr`, `asinPrice`, `asinFbaQuantity`, `asinFbmQuantity`, `asinDayAvailability*`) accept only `>=`, `<=`, `>` and `<`, where `>` behaves as `>=` and `<` as `<=` (the downstream SQL has closed bounds only) — so `{"<": 14}` matches 14 as well, and the strict-operator **rejection** described in SKILL.md is AdsList-only and does not reach this entity. Write the inclusive operator you actually mean and drop the boundary rows yourself. Any other operator — `=`, `eq`, `in`, `between`, `like` — is **rejected** rather than ignored: silently dropping the condition would return unfiltered rows while you believe the filter applied.

⚠️ A range whose lower bound exceeds its upper bound, e.g. `{"asinDayAvailability30": {">=": 100, "<=": 10}}`, is **rejected**. Such a condition compiles to an always-false predicate and returns zero rows, which is easy to report as a genuine "no products match this criteria" finding. Equal bounds (`{">=": 100, "<=": 100}`) are a valid single-point range and are accepted.

⚠️ Two bounds on the same side, e.g. `{"asinPrice": {">": 5, ">=": 10}}`, are also **rejected**. `>` and `>=` collapse to the same closed bound downstream, so which value survived would depend on map ordering. Keep at most one lower bound and one upper bound.

**orderBy supported fields**: `asin`, `asinTitle`, `asinBrand`, `asinBsr`, `asinPrice`, `parentAsin`, `asinFbaQuantity`, `asinFbmQuantity`, `asinDayAvailability7` / `14` / `30` / `60` / `90`, `parentAsinFbaQuantity`, `parentAsinFbmQuantity`, `parentAsinDayAvailability7` / `14` / `30` / `60` / `90`

⚠️ The inventory-based sort fields are ignored (falling back to no sorting) when no profile in the request can provide inventory data — otherwise the query would reference a column that does not exist.
