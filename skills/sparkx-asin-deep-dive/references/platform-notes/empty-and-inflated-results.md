<!-- Generated from docs/skill/shared-references/read-tools/platform-notes/empty-and-inflated-results.md; edit the source, not this copy. -->
# SparkX AI MCP read tools - empty, zero and inflated results

Part of the shared platform notes. Index: [../platform-notes.md](../platform-notes.md).

## Diagnosing Zero/Empty Results

Any of the 3 tools can legitimately return zero rows for reasons that have nothing to do with "no data exists." Before telling the user "there's no data for that," work through this sequence — don't jump straight to that conclusion from the first empty response:

1. **Check `isError`.** If `true`, this isn't an empty-data situation at all — it's an error (see [errors.md](errors.md)). Handle it as an error, not as "no results."
2. **Check `effectiveProfileIds`.** An unauthorized profile can no longer cause a silent empty result — that fails as `invalid_params` with `Requested profileIds contain unauthorized values` (see profileIds Authorization in [auth-and-scopes.md](auth-and-scopes.md)), so it shows up in step 1, not here. What this field is still good for: confirming you queried the store the user actually meant. If the user asked about "the JP store" and `effectiveProfileIds` holds the US profile, the empty result is a targeting mistake on your side — fix the profile and retry before concluding anything about the data.
3. **Check the date range for freshness effects (`get_ads_perf` only) — but note this is different from a range violation.** If `dateStart`/`dateEnd` genuinely exceed the 90-day span or 15-month lookback, that's a request-construction mistake that should surface as `isError:true` (`errorType: invalid_params`) per the error-handling rules in [errors.md](errors.md) — it should not come back as a silent empty success. If you're instead seeing `isError:false` with rows that look thin for a *valid* recent range, that is not a bug and not "no data exists": the **current store-local day is still accumulating**, and **conversion metrics for the last 7-14 days are still being attributed**. See "Data freshness" in [dates-and-timezones.md](dates-and-timezones.md) for which of the two you are looking at — they call for different answers.
4. **Confirm the requested fields/metrics are actually valid for the `factEntity`/`entity` in use** (see the Metrics × Entity Support Matrix). Requesting an unsupported combination is documented as a common source of `invalid_params` errors — so this should also come back as `isError:true`, not a silent empty result. If you're getting empty-but-non-error rows, an invalid metric/entity combination is an unlikely explanation; look at filters and data existence instead (steps 5-6).
   ⚠️ **This does not apply to `select` on `get_entity_metadata`.** An unknown name there is **dropped, not rejected**: the call succeeds, the field is simply missing from every row, and the only trace is `meta.hint` (`Unknown select fields ignored: [...]`). So a field that reads as empty everywhere is a spelling mistake until you have checked `meta.hint`, and "the call returned 200" proves nothing about the names you asked for. The `invalid_params` behaviour above is about **filters and metrics**, not about `select`.
5. **If you filtered by an id, check that the field and the value belong to the same id space.** Both spaces are filterable: `campaignId` / `adGroupId` / `targetId` / `keywordId` / `productAdId` take the internal id, `amazonCampaignId` / `amazonAdGroupId` / `amazonKeywordId` / `amazonTargetId` take the Amazon one. The mistake is the **mismatch** - e.g. passing an `amazonCampaignId` taken off a performance or log row as `campaignId`. That is a valid filter whose value matches nothing, so it returns zero rows **without an error**. **Judge by the field name the value came out of**, not by its length and not by which tool returned it: a `get_operation_log` row carries `entityId` (internal) and `amazonEntityId` / `amazonCampaignId` (Amazon) at the same time, and `portfolioId` is Amazon-side on `campaign` but internal on `portfolio`. The entity field tables are the source of truth.
6. **Remove your business filters (`filters`) and retry.** If removing filters (state=enabled, spend thresholds, etc.) suddenly returns rows, the entity/data exists but didn't match your filter conditions — the honest answer to the user is "nothing matches your filter criteria," not "you have no data at all." These are different statements — don't conflate them.
7. **If you still get zero rows after 1-6, confirm the entity itself exists** via `get_entity_metadata` (e.g. does this campaign ID actually exist for this profile?). A nonexistent entity and an existing-but-inactive-in-this-window entity warrant different answers to the user.

**Only after working through this sequence** can you responsibly tell the user "there's genuinely no data/activity in that range" — and even then, be specific about what you checked (e.g. "no spend recorded for campaign X between these dates, and the campaign does exist and is enabled") rather than a bare "no data found."

## A zero that means "unavailable" is not a value

Some fields return `0` where the honest answer is "Amazon does not provide this." The call
succeeds, the row looks complete, and the zero flows into a sum, an average, a chart or a
conversion rate as if it were measured. Knowing the field returns `0` is not enough - the rule
is that such a zero is **never read as a quantity**.

**Treat a zero as unavailable, not as none, whenever the field is one Amazon does not supply
for that row's store type, view or grain.** Report it as "not provided", leave it out of
totals and ratios, and never let it become a finding ("0 sessions", "0% conversion").

These three now come back as `null`. Server versions before the 2026-12-01 release answered `0`
for them, so a figure saved from an older run can still hold that `0`. Both mean unavailable.
Read neither as a quantity, and do not treat the `null` as a defect.

| Field | Where | Returns |
|---|---|---|
| `Sessions` | Vendor rows | `null` (older servers: `0.0`, even on an ASIN with millions in shipped sales) |
| `OrderedRevenue`, `OrderedTACOS` | `distributorView_: SOURCING` | `null` (older servers: `0`). See field-reference for the `MANUFACTURING` split |
| `AISpend`, `AISales` | hourly campaign grain, and `keywordPlacement` | `null` (older servers: `0`), matching `AIACOS` / `AIROAS` on the same rows |

Amazon does not report sessions to vendors, provides no ordered data for the self-supply view,
and has no AI figures below daily grain. None of these is "no traffic", "no revenue" or "no AI
spend".

**A `null` elsewhere in the row is not evidence that a `0` was measured**, and a `0` is not
evidence that the field was ever populated. Decide per field from the table above and from the
field reference, never from how the rest of the row looks.

**This rule outlives the three rows above.** It exists for the next field of this kind, not
for these: when a figure is zero and the field is one Amazon does not supply for that row's
store type, view or grain, say it is not provided rather than reporting a zero.

A derived zero is a different thing and is documented where it is derived - `OrganicSales`
floored at `0` is a computed result, not a missing value.

## Diagnosing inflated or non-reconciling numbers

> **Before diagnosing anything: are the two numbers even from the same source?** "Cross-source"
> does not only mean different MCP tools. It includes any of these:
>
> - the same period queried through different `get_ads_perf` fact entities or aggregation
>   levels, such as a campaign row versus summed ad-group, target, search-term, product-ad or ASIN
>   rows;
> - performance facts from `get_ads_perf` compared with current configuration from
>   `get_entity_metadata`, or with historical events from `get_operation_log`;
> - the same logical report run at different times while late-attributed orders or report rows are still
>   arriving, or before the current day's operation log is complete.
>
> **Common cases.** Use campaign facts for a campaign total; do not force that total to equal the
> sum of ASIN, product-ad, target or search-term detail. A campaign containing one requested ASIN
> still reports the whole campaign's spend, including its other products. Use ASIN/product-ad
> facts for product attribution instead. A metadata `dailyBudget`, a logged `currentBudget`
> change and performance `Spend` are three different concepts, not three readings of one
> number. Likewise, today's metadata describes what can act now; it does not prove what was
> configured when an older log event occurred.
>
> Different sources can refresh on different schedules and continue accepting late data, so two
> figures for the same dates can differ slightly. A few cents, a click or two, or a fraction of a
> percent is normally timing, not a defect. Record the tool, fact entity, aggregation level and
> run time before comparing results.
>
> **The rule: one judgement, one source.** Pick the source and entity level that answer the
> question, and compute every number for that judgement from it. When two sources must be shown,
> label both and explain whether the gap is expected semantics or refresh timing. Escalate only
> when like-for-like results from the same source, scope, dates and snapshot still differ by an
> amount material to the conclusion.

The opposite failure of the one above: the call succeeds, the rows look reasonable, and the
totals are several times the truth. It happens when a dimension from another entity doesn't
match one-to-one, so every fact row is repeated once per match, each copy carrying the full
value. Nothing errors.

**The known high-risk shape** is splitting a non-product entity by a product dimension
(`productAd.*`, `asin.*`, `sku.*`, `productLine.*`, `parentAsin.*` on a `campaign` / `adGroup` /
`target` / `searchTerm` / `keywordPlacement` query) - always check that one. The server rejects
some of these outright, but **rejection covers only the combinations already known to be
unsafe**; it is not evidence that everything it lets through is one-to-one. So also check any
cross-entity join whose cardinality you cannot confirm.

> **The check.** Re-run the same query **without** the extra dimension. `SUM(Spend)` across the
> split rows must equal the unsplit total. If it is larger, the rows are duplicated - do not
> report them.

**Recovering without changing the question.** Which fix is right depends on what was asked, and
they are not interchangeable:

| The user asked for | Do this |
|---|---|
| Ad performance per product ("spend / ACOS by ASIN") | Re-query with `factEntity: "productAd"` - its rows are one per advertised product |
| Targets or search terms **within** a product scope ("keywords that ran for this ASIN") | **Keep the original `factEntity`** and narrow it by ad group - three steps, see below |
| A real target x product or search-term x product cross-split | **Not available** - spend is not attributed per product at that level. Say so; do not substitute either row above |

Switching to `productAd` answers "how did this product do", not "which search terms ran for this
product". Silently swapping one for the other is a wrong answer, not a workaround.

**Narrowing target / search-term performance to a product takes three steps, not two**, because
the metadata and performance tools use different id spaces:

1. `get_entity_metadata(entity='productAd')` filtered to the ASIN or SKU -> gives the
   **internal** `adGroupId` (that row carries no `amazonAdGroupId`).
2. `get_entity_metadata(entity='adGroup')` filtered by those internal ids -> gives
   `amazonAdGroupId`.
3. Filter the performance query on `p.adGroupId_` with those distinct **Amazon** ids.
   `p.` is the fact table itself, so this filters it directly rather than joining ad-group metadata to do the same thing; it is also the form the backend's own split-query
   test uses. `adGroup.adGroupId_` returns the same rows, just less directly.

> ⚠️ **Skipping step 2 returns zero rows and no error.** Both `p.adGroupId_` and the
> dimension form `adGroup.adGroupId_` hold Amazon's id on the performance side, so an
> internal id is a valid filter that matches nothing. The
> `UNSUPPORTED_PERFORMANCE_JOIN` error message describes only steps 1 and 3 - following it
> literally produces an empty result that reads as "this product had no search terms", which is
> a wrong answer, not an empty one. This is case 5 of the zero-results checklist above.

Report the outcome for what it is: **search terms or targets in the ad groups that contain this
product**. An ad group usually holds several products, so this is a scope, not an attribution -
never state or imply that the spend or traffic belongs to that ASIN.

Two giveaways in the rows themselves: **identical values repeated across products** (the same
spend and orders on every ASIN is one value copied, not a coincidence), and **a filtered total
larger than the unfiltered one**, which is never possible.
