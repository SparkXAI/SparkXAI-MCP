# Queries and resource identifiers

## Find and inspect labels

| Need | `query_labels` request |
|---|---|
| Browse top-level labels | `action=search` with `profileIds` and optional `filters`. Omit `filters.parentId` or pass `"0"` |
| Browse children of one parent | `action=search` with `filters.parentId` set to the parent id as a decimal string |
| Find a label by its full name | `action=find_by_name` with `filters.name`. Matches roots and children together and returns each match's id and, for a child, its parent name |
| Look up known ids | `action=search` with 1-20 `labelIds` as decimal strings. Omit filters and pagination |
| Read permissions, rules or schedule | `action=detail` with 1-20 `labelIds`. Omit filters and pagination |
| Preview automatic names before creating | `action=auto_names` with `autoRule`. Returns proposed names **without saving anything** |

`search` filters: `name` (substring, max 200 characters), `parentId`, `creatorIds` (up to 200
known **label creator** user ids - not administrators), `creatorNames`, `hasResourceTypes`
(`CAMPAIGN` / `KEYWORD` / `PRODUCT`, matches any selected type), `labelPermissionTypes`
(`PRIVATE` / `PUBLIC_READ` / `PUBLIC_COLLABORATIVE`), and `labelTypes`.

**`creatorNames` is the one filter that can fail the call rather than return nothing.** It takes
1-200 names, each matched against the creators visible in the selected authorized shops: the
account name first, then the display name. Matching trims and ignores case, but is otherwise
exact - no substring. A name that matches nothing, or matches more than one creator, is refused:

```
No visible label creator matched a requested username.
Multiple visible label creators matched a requested username. Provide the exact account name.
```

So a creator the user named is a dead stop, not an empty list - say which name failed and ask,
rather than reporting "this person has no labels". `creatorIds` and `creatorNames` can be sent
together; they resolve into one set.

**`labelTypes` is not a partition.** `RULE` means manual labels with rule-based associations,
`NORMAL` manual labels with manual associations, `AUTO` labels generated from campaign names -
and a mixed `NORMAL_RULE` label **appears in both the `RULE` and the `NORMAL` result**. Select
`NORMAL_RULE` on its own only when the user explicitly wants the mixed ones.

### Paging, and the one trap in it

| | `search` | `find_by_name` |
|---|---|---|
| default page size | 25 | 25 |
| maximum page size | **200 labels** | **25 parent groups** |
| `page` | 1-10000 | 1-10000 |

The two maxima differ: a page size that works for `search` is rejected by `find_by_name`. Carry
the filters and page size forward when you turn the page, and reset `page` when the shop or any
filter changes. **Nothing in `meta.actions` turns the page for you here**: other read tools get
a ready-made `next` action, but these put their paging fields in `data`, not `meta`, so none is
generated - build each next page yourself. An empty page and the reported match total are separate facts - if the response
omits the total or contradicts an earlier one, say so rather than reconciling it silently.

```json
{"action":"search","profileIds":["900001"],"filters":{"name":"launch","labelPermissionTypes":["PUBLIC_READ"]},"page":1,"pageSize":25}
```

ID-based queries need a readable label **and** at least one selected authorized shop associated
with that label.

## Query associations in either direction

`query_label_resources` takes exactly one field in `associationQueryTarget`.

| Target | Other inputs | Result |
|---|---|---|
| `labelIds` | 1-20 ids and one `resourceType`. `action=items` (default) for rows, `action=count` for counts | Items page 1 / 20 rows by default, up to 200 per page. For `count`, omit pagination; a label with none is reported as zero |
| `asins` | 1-200 ASINs | the visible labels on each ASIN |
| `keywords` | 1-200 exact keyword texts, original case and whitespace preserved | the visible labels on each keyword text |
| `campaigns` | 1-200 objects: `resourceKey` = internal campaign id string, `dataSource` = `sponsoredProducts` / `sponsoredBrands` / `sponsoredDisplay`, `campaignProfileId` = authorized shop id as a **decimal string** (`"900001"`; a JSON number or a leading zero is rejected) | the visible labels on each campaign |

For the `asins` / `keywords` / `campaigns` directions pass only `profileIds` and
`associationQueryTarget` - omit `action` and `resourceType`.

**The shop scope is not symmetric, and this decides what a delete will touch.** Campaign items
and counts are scoped to the **selected shops**; keyword and product associations are **shared
across every shop the label belongs to**. So a keyword or ASIN association you did not see in
one shop's view can still exist, and removing it affects all of them.

**Every resource you ask about comes back, including the ones with no labels.** The reverse
lookups return one item per resource you passed, with `labels: []` when it carries none - so an
empty list means "asked, and it has none", and a resource missing from the response altogether
is a different thing worth reporting. Either way this is scoped to what is **visible** to you;
it is not proof the resource is unlabelled for everyone.

**Keyword rows say which source matched.** On the `keywords` direction each label carries
`dataSources`, holding `keyword` and / or `searchTerm` - the same label can be attached through
either, and the field is omitted when empty.

```json
{"profileIds":["900001"],"associationQueryTarget":{"campaigns":[{"resourceKey":"10501","dataSource":"sponsoredProducts","campaignProfileId":"900001"}]}}
```

## Association record ids

`manage_label_resources` with `remove` or `update` does not take campaign ids, keyword texts or
ASINs - it takes **association record ids**, the `id` of the row that links a label to a
resource. Read them first with `query_label_resources` `action=items` on the same label and the
same `resourceType`, then copy each row's `id` as a decimal string. A label id, a campaign id, a
keyword text and an ASIN all identify something else.
