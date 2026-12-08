<!-- Generated from docs/skill/shared-references/read-tools/platform-notes/currency-and-ratios.md; edit the source, not this copy. -->
# SparkX AI MCP read tools - currency, percentages and store attribution

Part of the shared platform notes. Index: [../platform-notes.md](../platform-notes.md).

## Currency Rules

Amount fields carry a `currency` indicator, but the exact mechanism differs by tool/entity — read carefully, this is a common source of dollar-amount misinterpretation with multi-store customers.

### get_ads_perf

| Scenario | Outer `currency` | Behavior |
|---|---|---|
| Single profile | That profile's local currency code (e.g. `"JPY"`) | All monetary metrics (Spend/Sales/CPC/etc) in local currency |
| Multiple profiles | `"USD"` | All monetary metrics auto-converted to USD |

**Exception**: the `asin.asinPrice_` dimension field (product list price) is **always local currency** and is NOT affected by the USD conversion above, even in a multi-profile query. If `select` includes `asin.asinPrice_` on a multi-profile call, that one field's value does not match the outer `currency=USD` — cross-reference `profile.countryCode_` to determine its actual currency.

### get_entity_metadata

**One rule, one place.** Which entities carry a per-row `currency`, which carry only
`meta.currency`, which carry neither, and when a `USD` label is a real answer versus a failed
lookup - all of that lives in **`query-entity-metadata`'s field reference**, under "Where the
currency lives, per entity". It is not repeated here, because a table copied into 24 files
drifts the moment the behaviour changes.

The two things worth knowing without opening it:

- **Amounts are never FX-converted.** Every figure is in its own store's currency, whatever
  label the envelope carries.
- **A `USD` in `meta.currency` may mean "could not resolve".** Do not sum across stores, and
  do not label a multi-store figure as USD, on the strength of that code alone.

### get_operation_log

Amount-bearing fields (e.g. `previousValue`/`newValue` for a `dailyBudget` change) are always **local currency** — there is no cross-profile USD conversion for logs. Each row carries a `currencyCode` field (e.g. `"USD"`/`"JPY"`) mapped from that row's `countryCode`.

This tool *may* also emit an outer `currency`, inferred from the rows: if every row shares one currency you get that code, if the result mixes currencies you get the literal string **`"mixed"`**, and if no row carries a currency the field is absent. **`"mixed"` is not a currency** — never render an amount as "123 mixed" or sum across rows when you see it; fall back to each row's own `currencyCode` and either report per-store or state that amounts aren't directly comparable.

## Ratio Metric Display Rule

**Use the confirmed field list below rather than generalizing from a metric's name.** The server explicitly calculates these percentage metrics on a ×100 scale.

### Confirmed ×100 percentage metrics

Checked one by one against the SQL the server builds: `ACOS`, `CTR`, `CVR`, `AdsCVR`, `TACOS`,
`ShippedTACOS`, `OrderedTACOS`, `AIACOS`, `DPVR`, `NTBOrdersRate`, `NTBUnitsRate`, `NTBSalesRate`,
`ViewableImpressionsRate`, `AdsSalesRate`, `AdsOrdersRate`, `AdsUnitsRate`,
`AdsSalesSameSKURate`, `AdsOrdersSameSKURate`, `Video5SecondViewRate`,
`UnitSessionPercentage` and `UnavailabilityRate` all end in `* 100`. `BuyBoxPercentage` comes
out on the same scale: its source column is already 0–100, and the expression divides by 100
only to weight by page views, then multiplies back (prod source median 96.4). `aiGroup.targetAcos_` on
`get_entity_metadata` is on the same scale.

For the fields listed above:

- **The number is already ×100 — never multiply or divide by 100 again.**
- **Append `%` when you show it.** `"ACOS": 17.61` is 17.61%, and `"TACOS": 17.61` is 17.61%
  too. Relaying the bare number reads as a ratio and understates it a hundredfold.
- **Filters take the same ×100 number, with no `%` in the JSON**: `{"ACOS": {"<": 20}}` means
  "under 20%". `{"ACOS": {"<": 0.2}}` means "under 0.2%", which is almost never intended.

**`UnavailabilityRate` changed scale.** It used to come back as a 0–1 ratio rounded to two
decimals (`0.99`); it is now on the same ×100 scale as the fields above (`99.29` = 99.29%), and
its filters take the ×100 number too (`{"UnavailabilityRate": {">": 20}}` = over 20%). A figure
pulled before the change is a hundredth of today's - convert it before comparing.

### Passed through from the source, already 0–100

`VTR` and `TopOfSearchIS` get no `* 100` here, but their source columns are themselves on a
0–100 scale (prod samples: `VTR` median 22.5; `TopOfSearchIS` 5.09 / 44.82 / 69.98, max 100).
Show them with `%` and don't rescale them, exactly like the list above.

- **`VTR` is summed across rows**, not averaged. One entity on one day stays within 0–100;
  a query that rolls several days or entities into one row can return more than 100, which is
  no longer a rate. Break it down by day and entity, and don't present a rolled-up value above
  100 as a percentage.

### `vCTR` - don't use it as a percentage

`vCTR` is also passed through, but its source values are out of range for any rate (prod raw
rows: 99th percentile around 4696, max 80000). That is an upstream calculation problem, not a
scale this service applies. Don't show it as a percentage, don't apply thresholds to it, and
don't rescale or clip it to make it look plausible. If the user asks for it, give the raw number
and say the field's calculation is under review.

### Everything else

Do not infer a field's scale from its name. A field not covered above has no confirmed scale -
follow its field-specific contract, and do not rescale it merely because its name implies a
rate or percentage.

`ROAS`, `AIROAS`, `CPC`, `CPA`, `CPO` are **not percentages** — plain ratios or currency-per-unit (e.g.
`ROAS: 5.68`). Neither is `vCPM`: its expression multiplies by 1000, because it is a cost per
thousand viewable impressions - never append `%` to it.

## Multi-Profile Row Attribution

When a call spans **more than one** `profileId`, make sure the response can actually be attributed back to a specific store before presenting results — rows with the same campaign/entity name across different stores are otherwise indistinguishable to the user.

- **`get_ads_perf`**: add `"profile.profileId_"` (and usually `"profile.profileName_"`) to `select` whenever `profileIds` has more than one entry, so each row carries its store identity.
- **`get_entity_metadata`**: check whether the entity's returned rows include a `profileId` field (e.g. the `asin` entity does — see its Currency example). If the entity type you're querying doesn't surface `profileId` on its own, either issue one call per `profileId` or cross-reference by combining with a `get_ads_perf`/`asin` call that does carry `profileId`, before presenting a merged answer across stores.
- **`get_operation_log`**: every row already carries `profileId` (see ChangeLogVO fields) — map it to the store's `profileName` using the `profiles` list from `get_user_authorized_context` before describing a change to the user, especially when `entities`/`resourceIds` span multiple stores with same-named campaigns.
