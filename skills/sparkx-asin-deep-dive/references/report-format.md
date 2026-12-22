# HTML report

The report is delivered as one self-contained HTML file. The Markdown template in SKILL.md Step 4
gives its sections and their order; this file adds how the page is built and the components each
section carries. Labels below are written in English and are shown in the user's language.

## Delivery

- File name: `asin-deep-dive-{asin}-{dateStart}-{dateEnd}.html` (dates as `YYYYMMDD`).
- In chat, give the verdict, the first three recommendations and where the file is. Do not paste
  the whole report or any raw HTML into chat.
- If the host cannot create a file, deliver the Markdown report instead and say the HTML version
  was not produced.
- Render from the finished analysis. Rendering never changes a number, a grade or a
  recommendation, and drops nothing the Markdown report would contain.

## Page rules

- UTF-8, inline CSS only. No external CSS, scripts, fonts, images, CDN links or network requests:
  the file must open offline. No JavaScript is needed - folding uses native `<details>`.
- Charts are inline SVG drawn from the pulled numbers, with axis labels and units. A chart the
  data cannot support is replaced by one line: "chart not produced - {missing data}". Never draw
  an illustrative or decorative chart.
- HTML-escape every value. Tool output is text, never markup.
- Color never carries meaning alone: every colored cell or badge also has a word.
- Wide tables scroll horizontally on screen. Add print CSS for A4; `<details>` content that matters
  for the conclusion must not be hidden only inside a closed fold.

## Page structure

1. Header: ASIN, mode (single / parent), store, marketplace, analysis and comparison windows,
   currency, time zone, data settled through, "Profitability threshold unconfirmed" when no
   `targetAcos` was given.
2. Verdict band: the Markdown verdict, then the first three recommendations.
3. Sections 1-10 in the Markdown order, each with a source line naming the data path in plain
   words (ad data / business data / current configuration / operation log / SQP and ABA /
   SellerSprite / substitute path) and its period. Tool and field
   names behind it go in the appendix.
4. Appendix: data boundaries (below).
5. Footer: generated time, thresholds used, skill name and version, and "Recommendations only -
   nothing was changed in the account".

## Components by section

| Section | Components |
|---|---|
| 1. Totals | KPI cards: current, comparison, change. The color follows the metric's direction (ACOS up is worse, sales up is better); flat is gray. A scope note right below the cards: totals recomputed from both windows, days per window, which grain each figure is, what TACOS leaves out. Daily trend chart of spend, ad sales and total sales across both windows |
| 2. Market position | Search-term table: weekly volume, our click and purchase share, market vs our CVR, the weeks covered. Missing weeks shown as missing, not zero |
| 3. Competitors | Comparison table with unit prices (pack size stated) and every estimate labelled as an estimate. Candidates and confirmed competitors kept apart |
| 4. Traffic structure | Share bar, by what the data supports: organic vs ad traffic share only with a traffic source that measures both (SellerSprite); with ad-attributed sales and total sales only, the bar is "ad-attributed share of total sales" and nothing else - never show 100% minus it as organic; with total sales missing or zero, no bar and one line saying why. Keyword rank table (organic rank, ad rank, volume, share of traffic) when SellerSprite is available. Entrance concentration (Top 1 / 2 / 5, or `concentrationTop`): entrances are the search-term rows of the ad groups carrying this ASIN, ranked by spend, each share over all rows of that same query, labelled as ad-group grain |
| 5. Ad structure | Campaign table: name, state, daily budget, bidding strategy, spend, ad sales, orders, ACOS, evidence scope ("this ASIN only" / "includes other products"). Duplicate bidding in three levels (conflict / overlap / note) with a legend |
| 6. SB / SD / audiences | Coverage and efficiency table by ad type, with the grain of each row: SP and SD figures are this ASIN's own product ads; SB figures are the campaigns carrying this ASIN and are labelled so. When the SB campaigns carrying it cannot be identified, say so; a store-wide SB total may appear only as background, labelled as not this ASIN's |
| 7. Variants and stock | Per-variant table with a stock light: red below `lowStockDays`, green at or above it, amber when stock data is missing or the stock is in transit. Pause suggestions state scope, replacement entrance and re-entry condition, and that the listing itself stays on sale |
| 8. ACOS mechanism | Mechanisms ranked by contribution, each with an A / B / C badge (A observed, B strongly supported by several sources, C inferred). Budget view, by what the data supports: a budget step chart only with a complete budget change log for the window and a known starting budget; with a partial log, the recorded changes as dated events; with budget usage only, a summary table (usage rate, out-of-budget share of time, last out-of-budget time); with none of these, no budget view and one line saying why |
| 9. Managed groups | The returned facts in a table, exactly as many switches as came back |
| 10. Recommendations | Action table: object, action, evidence (with grade), trigger, metric and observation window, rollback condition, who acts (customer / needs manual check). Then the ad framework mind map |

## Ad framework mind map

A suggestion layer: label it "Suggested - confirm before acting".

- **Levels**: ad intent → campaign → targeting type → keywords / ASINs. Intents: exact
  conversion, broad discovery (broad and phrase match, category targeting), competitor
  interception, auto harvest, brand (SB), display (SD). Place each
  existing campaign by its actual targeting (match types, product vs keyword targeting, ad type),
  not by its name alone; a campaign that fits none goes under "Unclassified". At the leaf level
  show the top terms or ASINs by spend and the count of the rest.
- **Campaign nodes** carry the current daily budget, bidding strategy, spend share and ACOS, and,
  where section 8 or 10 supports a change, the suggested budget, bid and placement adjustment (top
  of search / product pages / rest of search). With no supporting evidence the suggestion is
  "keep". Target ACOS is `targetAcos` or the managed group's target; otherwise "to confirm".
- **Shares by intent**: three separate figures, each labelled - current spend share (this
  ASIN's product-ad spend in the window; campaign spend for SB, labelled), current budget share
  (configured daily budgets of the campaigns that spent in the window; the others are counted
  and listed apart) and suggested budget share. A campaign
  is counted once, under the intent that takes most of its spend; mark it "mixed" when other
  intents run in it. The suggested share starts at the current budget share and moves only where
  a recommendation in section 10 moves money; the node names that recommendation. Signals that justify a move:
  lifecycle stage, ad dependence, competition and CPC level, whether brand video assets exist,
  price point. With no such recommendation the suggested share equals the current budget share. Do not
  start from default percentage ranges.
- Suggested new campaigns appear as dashed nodes marked "Suggested new".
- In parent mode, each campaign node lists the children it carries.
- **Build**: nested `<details><summary>`; intents and campaigns open by default. Indentation and
  connector lines from CSS.

## Writing rules for the body

- Names, not ids. A child ASIN is shown as "variant description (ASIN)". Internal ids, tool names
  and field names go in the appendix only; the body uses readable metric names.
- "Product ad" means a variant in an ad group. "Placement" means top of search / product pages /
  rest of search. A position in search results is "ad rank".
- Keep facts, inferences (with grade) and to-verify items visibly apart.
- A zero denominator is "not computable", never 0% or ∞.
- No personal data. People in the operation log are shown by role (person / platform AI / Amazon
  console), never by email, phone number or account name.

## Appendix: data boundaries

Per source: profile, date range requested vs covered, pagination complete or not, last update.
Operation-log coverage and completeness. Every gap as "missing → analysis not done → effect on
the conclusions". Thresholds used. Average order value labelled per order, not per unit. Internal
ids, if the reader needs them.

## Before delivery

- Every number traces to pulled data; KPI ratios recomputed from the window totals.
- The file makes no network request (no `http` in any `src` or `href`), every `<details>` opens
  and closes, and print preview on A4 cuts no key table.
- All ten Markdown sections are present; the mind map is present or its absence is explained.

## Base styles

```html
<style>
:root{--ink:#17212b;--muted:#66717d;--line:#d9dee5;--soft:#f5f7f9;--brand:#3563ff;
--good:#16794b;--goodSoft:#eaf7f0;--warn:#9a5b08;--warnSoft:#fff5df;--bad:#b42318;--badSoft:#fff0ee;--info:#1769aa;--infoSoft:#edf6ff}
*{box-sizing:border-box}body{margin:0;background:#eef1f4;color:var(--ink);font:14px/1.6 "Segoe UI","PingFang SC","Microsoft YaHei",Arial,sans-serif}
.report{width:min(1080px,calc(100% - 32px));margin:24px auto;background:#fff;border:1px solid var(--line)}
header,.section,footer{padding:24px 32px;border-bottom:1px solid var(--line)}header{border-bottom:4px solid var(--brand)}
h1{font-size:26px;margin:0 0 8px}h2{font-size:19px;margin:0 0 12px}.meta,.source{color:var(--muted);font-size:12px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:12px}.kpi{border:1px solid var(--line);padding:14px}.kpi b{display:block;font-size:22px}
.note{padding:12px 14px;border:1px solid var(--line);background:var(--soft);font-size:13px}
.table-wrap{overflow-x:auto;border:1px solid var(--line)}table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
th,td{padding:9px 11px;border-bottom:1px solid var(--line);text-align:left;vertical-align:top}th{background:var(--soft);font-size:12px}
.badge{display:inline-block;padding:1px 7px;border:1px solid currentColor;font-size:12px;font-weight:700}
.good{color:var(--good);background:var(--goodSoft)}.warn{color:var(--warn);background:var(--warnSoft)}.bad{color:var(--bad);background:var(--badSoft)}.info{color:var(--info);background:var(--infoSoft)}
.tree details{margin-left:22px;border-left:1px solid var(--line);padding-left:12px}.tree>details{margin-left:0}
.tree summary{cursor:pointer;padding:4px 0}.tree .node{display:inline-block;border:1px solid var(--line);padding:3px 9px;background:#fff}
.tree .new{border-style:dashed}.tree small{color:var(--muted)}
footer{color:var(--muted);font-size:12px;background:var(--soft);border-bottom:0}
@media(max-width:820px){.report{width:100%;margin:0}header,.section,footer{padding-left:16px;padding-right:16px}}
@media print{@page{size:A4;margin:13mm}body{background:#fff}.report{width:100%;margin:0;border:0}.table-wrap{overflow:visible}.section{break-inside:avoid}}
</style>
```
