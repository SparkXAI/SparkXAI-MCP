# Queries, paging and response shape

Every request below is `query_product_lines`. `profileIds` is optional on all of them (see the
scope rules in `SKILL.md`; without it the product center picks the default shops, with no limit on
their number); it is omitted from the examples. `list` and `children` return the shops actually
used in `meta.effectiveProfileIds`.

## list - top-level lines with their children

```json
{"action":"list","name":"shoe","sortKey":"update_time","orderBy":"descending","page":1,"pageSize":20}
```

| Parameter | Values |
|---|---|
| `name` | contains match, up to 150 characters. A top-level line is returned when **its own name or any child's name** matches, and its `children` are filtered by the same text - so a line that matched only on its own name comes back with `children: []` |
| `sortKey` | `create_time` (default), `name`, `update_time`. There is no sort by ASIN count |
| `orderBy` | `descending` (default), `ascending` |
| `pageSize` | 1-200, default 20 |

Only top-level lines that share at least one shop with the call are returned. The order is not
"pinned first" as on the page, and the virtual "Other" node is never returned.

Each row:

```json
{
  "id": "68505", "name": "Shoes", "parentId": "0", "level": 1,
  "profileIds": ["1001", "1002", "1003"],
  "boundAsinCount": 12, "validAsinCount": 9,
  "creator": {"id": "10", "name": "a@x.com(A)"}, "updater": {"id": "11"},
  "createTime": 1765000000000, "updateTime": 1765100000000,
  "children": [{"id": "68506", "name": "Running", "parentId": "68505", "level": 2,
                "boundAsinCount": 7, "validAsinCount": 5, "creator": {"id": "10"}, "updater": {"id": "10"},
                "createTime": 1765000000000, "updateTime": 1765000000000}],
  "searchedTotalChildrenCount": 1
}
```

- `level` is 1 for a top-level line and 2 for a child. `parentId` is `"0"` for a top-level line.
- `profileIds` (decimal strings) appears **only on top-level lines** and lists **all** shops the
  line is bound to, not only the shops of this call; every one of them is inside your scope,
  because a line bound to a shop outside it is not listed. A child line has no shops of its own: it follows its parent.
- `createTime` and `updateTime` are millisecond timestamps in UTC.
- `children` holds at most 200 child lines. When `searchedTotalChildrenCount` is larger than the
  number of children returned, the rest is cut off; `meta.hint` names the affected lines. Read
  the remaining children with `action=children`.
- `meta.total` is the number of **top-level** lines you may see, children not counted.

## children - page one line's child lines

```json
{"action":"children","productLineId":"68505","page":2,"pageSize":50}
```

`productLineId` must be a **top-level** line in the scope of the call. Rows are child lines
(no `profileIds`, no `children`), `meta.total` is the number of children of that line, and the
`name`, `sortKey`, `orderBy` and paging parameters work as in `list`. The id of a child line is
refused (code 180004, "does not exist or is not a top-level product line"), and so is an id that
does not exist in the tenant (code 180006).

## asins - ASINs under one product line

```json
{"action":"asins","productLineId":"68506","page":1,"pageSize":100}
```

- `productLineId` is a line with **no children**. A top-level line with children is refused with
  a message pointing at its child lines: list them with `action=children`, then read each.
- `pageSize` is 1-500, default 100. Rows are `{asin, parentAsin, title, image}`; empty fields are
  left out. They are sorted by `asin` ascending, and an ASIN bound through several shops appears once.
- **Only ASINs that exist in the shops of the line (or of the `profileIds` you pass) and pass your
  ASIN permission are listed**, so the count can be lower than `boundAsinCount`. `meta.total` is
  that visible count.
- A page number past the end returns no rows with `meta.total` still set.

## by_asins - which product lines hold these ASINs

```json
{"action":"by_asins","asins":["b00000000a","B00000000B"]}
```

Child ASINs (the default) - 1 to 200 per call, no `profileIds` (passing it is refused):

```json
{
  "asinType": "CHILD",
  "productLines": [
    {"id": "68505", "name": "Shoes", "parentId": "0", "level": 1,
     "creator": {"id": "10", "name": "a@x.com(A)"}, "updater": {"id": "11"},
     "children": [{"id": "68506", "name": "Running", "parentId": "68505", "level": 2,
                   "creator": {"id": "12"}, "updater": {"id": "10", "name": "a@x.com(A)"},
                   "asins": ["B00000000A"]}]},
    {"id": "70001", "name": "Bags", "parentId": "0", "level": 1,
     "creator": {"id": "10"}, "updater": {"id": "10"}, "asins": ["B00000000B"]}
  ],
  "unmatchedAsins": ["B00000000C"],
  "filteredOutLineCount": 0
}
```

- Top level of the result = top-level lines, sorted by name. A line with children carries only
  the matching `children`, and the ASINs sit on those children; a line **without** children carries
  `asins` itself.
- **Every line, parent and child, has its own `creator` and `updater`.**
- `unmatchedAsins` are the submitted ASINs (upper-cased, de-duplicated, in the order given) that
  sit in no **visible** product line. List them; do not report them as errors. An ASIN that sits
  only in an omitted line (see `filteredOutLineCount`) is listed here too.
- ASIN format is checked by the product center (a 10-character ASIN starting with `B`, or 9 digits
  followed by `X` or a digit, in any letter case). **One bad ASIN refuses the whole call**, and the
  message gives the count and the first few. Nothing is trimmed, so remove spaces yourself.
- **ASIN permission does not apply here.** An ASIN you may not see on the `asins` action still
  shows its product lines. Instead, **a line bound to any shop you may not use (outside your
  token's authorization, your Sponsored shop list or the SP-API-authorized shops) is left out of
  the result** - its name, creator and ASINs are not returned, and when a top-level line is left
  out its children go with it. The call does not fail: `filteredOutLineCount` is the number of
  lines left out (always present, 0 when none), and when it is above zero `meta.hint` says so. Tell
  the user that the result is incomplete: "N product line(s) were omitted because their shops are
  outside your authorization scope". Do not call `unmatchedAsins` "in no product line" then.
  Lines with no associated shop at all are not left out.

Parent ASINs - `asinType=parent`, up to 5000 ASINs, optional `profileIds` (without it the product
center expands them in the default shops; `meta.effectiveProfileIds` is only set when you pass
`profileIds`):

```json
{"action":"by_asins","asinType":"parent","asins":["B0PARENT01"]}
```

The result has three layers - `parentAsins[].childAsins[].productLines[]` - and the product line
nodes carry no `asins`. A parent ASIN with no child in a product line is left out of
`parentAsins` and listed in `unmatchedAsins`.

## Paging

`list`, `children` and `asins` fill `meta.page`, `meta.pageSize`, `meta.hasNextPage` and
`meta.total`. When `hasNextPage` is true, `meta.actions` contains the same call with the next
`page`; send it as it is. `by_asins` has no paging.

## Related fields in `get_entity_metadata` (entity `asin`)

Each item of an ASIN row's `productLines` carries the parent and child ids and names, plus the
creator and updater of **both** lines: `productLineParentCreatorId` / `productLineParentCreatorName`,
`productLineParentUpdaterId` / `productLineParentUpdaterName`, and the same four with `Child`.
`productLineCreator` is older and means the **parent** line's creator id only. That entity is
limited to the shops you select and has no total; to list product lines, or to look up the
product lines of specific ASINs across stores, use this tool.
