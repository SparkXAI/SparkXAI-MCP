<!-- Generated from docs/skill/shared-references/read-tools/platform-notes.md; edit the source, not this copy. -->
# SparkX AI MCP Read Tools — Shared Platform Notes (index)

Behavior common to the 3 read tools (`get_ads_perf`, `get_entity_metadata`, `get_operation_log`),
plus the scopes of the 2 market-data tools. Every skill that reads platform data carries this
folder inside its own `references/`, so it travels with the skill even when a Skill Hub installs
one skill at a time. All copies are generated from one source and are identical. When these notes
point at another skill they name it rather than link to it, because skills install independently.

**Read this index, then open only the topic file your question needs.** Each file is small enough
to read in one go.

| Topic file | Read it when |
|---|---|
| [auth-and-scopes.md](platform-notes/auth-and-scopes.md) | Before the first call: call `get_user_authorized_context` first and pass only its `profileIds`; which scope each tool needs; one unauthorized `profileId` fails the whole call |
| [tool-selection.md](platform-notes/tool-selection.md) | Choosing the tool for a question (metrics vs. configuration vs. change history vs. budget usage), mapping words like "orders", "AI ads", "last week" to fields, filters and dates |
| [errors.md](platform-notes/errors.md) | A call returned `isError: true`: what each `errorType` means, which ones to retry, rate limits, and why a `null` filter value is rejected |
| [empty-and-inflated-results.md](platform-notes/empty-and-inflated-results.md) | Zero rows, a `0` or `null` that may mean "not provided", or totals that are too large or do not reconcile across sources |
| [pagination.md](platform-notes/pagination.md) | Paging any of the 3 tools: `pageSize` limits, sorting on a unique ID, the two `get_operation_log` modes and label-noise exclusion |
| [dates-and-timezones.md](platform-notes/dates-and-timezones.md) | Date span limits (90 days, 7 for hourly, 15-month lookback), today's partial data, date formats, `get_operation_log` timestamp timezones |
| [currency-and-ratios.md](platform-notes/currency-and-ratios.md) | Money across stores (USD conversion vs. local currency), which metrics are already ×100 percentages, labelling rows by store |
| [common-pitfalls.md](platform-notes/common-pitfalls.md) | A one-page checklist of the mistakes above |
| [naming-in-answers.md](platform-notes/naming-in-answers.md) | Writing the answer: names first, Amazon ids only when asked, never a bare internal id |

**Five rules worth knowing without opening anything:**

1. Call `get_user_authorized_context` first; take `profileIds` from it verbatim.
2. Check `isError` before reading `rows`; quote `requestId` when you report a failure.
3. Budget used / left today comes from `get_entity_metadata` `entity=campaign` flat fields
   (`remainingBudget`, `currentBudgetUsagePercentage`), never from `dailyBudget - Spend`.
4. `get_ads_perf` spans at most 90 days per call (7 for hourly); split longer ranges.
5. An out-of-range `pageSize` is an error on all 3 tools; sort on a unique ID before paging.
