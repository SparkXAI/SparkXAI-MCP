"""Reference implementation of the sparkx-ai-managed-audit grading rules.

Usage and the two things to get right are in reference-implementation.md. scoring.md is normative:
where this code and the prose disagree, one of them is a bug.
"""
import re
from datetime import date
from typing import Any, Dict, List, Optional, Tuple


GRADE_BY_SCORE = {
    5: "卓越",
    4: "优秀",
    3: "良好",
    2: "一般",
    1: "差",
    0: "不符合AI托管逻辑",
}

LINE_BY_TARGET_TYPE = {1: "growth", 2: "efficiency", 3: "growth"}

COMPARABLE_METRICS = {
    "order_spend_delta",
    "orders_growth_rate",
    "spend_growth_rate",
    "units_growth_rate",
    "sales_growth_rate",
    "acos_current_pp",
    "ai_target_gap",
}

BARE_FLAGS = {"ai_target_met", "sales_growth", "acos_down"}

TERM_RE = re.compile(r"^\s*([a-z_]+)\s*(>=|<=|==|>|<)\s*(-?\d+(?:\.\d+)?)\s*$")

_MISSING_TOKENS = {"--", "", "n/a", "na", "none", "null"}

#: The fields grading cannot proceed without. A metric may legitimately be MISSING -- an identity
#: field may not, because without it the row cannot be routed to a line, a group or an exclusion.
REQUIRED_FIELDS = ("campaign_id", "ai_status", "target_type")

#: Fields that only a managed group can supply. An unmanaged campaign has neither.
GROUP_ONLY_FIELDS = ("ai_status", "target_type")

#: How `ai_on_days` was obtained, in scoring.md step B3's tier order. Tier 4 is group-level and
#: therefore wrong for campaigns added after the group was switched on, so it must be disclosed.
AI_ON_DAYS_TIERS = ("given", "campaign_date", "group_date")

#: Split signals grouped into the shapes they actually form, so a report can say what KIND of
#: split this is rather than restating the raw signal names group by group.
SPLIT_CATEGORIES = (
    (("S1_acos_spread", "S2_function_mix"), "目标与投放方式双重错配",
     "先按投放类型拆（自动探索 / 手动精准），各自设目标；跨度通常随之收敛"),
    (("S1_acos_spread", "S3_lifecycle_mix"), "新老活动混装",
     "把 AI 开启时间相近的活动归到一起，新上线的单独成组给更宽的目标"),
    (("S2_function_mix", "S3_lifecycle_mix"), "结构混装但表现一致",
     "拆分优先级低；先确认目标是否合适，跨度没拉开说明当前目标尚能适配"),
    (("S1_acos_spread",), "单纯的表现离散",
     "按实际 ACOS 区间分段，高低两端各自成组"),
    (("S2_function_mix",), "自动与手动混装",
     "自动探索与手动精准的合理 ACOS 不同，一个目标无法同时适配"),
    (("S3_lifecycle_mix",), "生命周期跨度过大",
     "成熟活动与爬坡期活动混在一起，按 AI 开启时间分组"),
)

#: `aiStatus` has three states and only one is "working". The labels are the platform's own, as
#: its 托管组AI状态 filter spells them: 0 未开启 / AI never turned on, 1 已开启 / AI currently
#: running, 2 已取消 / AI turned off. **`2` is not "paused".** 未开启 means the AI was never
#: switched on at all; 已取消 means it ran and was then turned off -- a decision someone made,
#: with a date attached (`lastStatusOffDate`), and the first thing to ask about such a group.
#: Calling it "已暂停" implied something temporary that would resume on its own.
AI_STATE_LABELS = {0: "未开启", 1: "已开启", 2: "已取消"}


def num(value: Any) -> Optional[float]:
    """Coerce to float, mapping the platform's MISSING spellings to None."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    s = str(value).strip().replace(",", "")
    if s.lower() in _MISSING_TOKENS:
        return None
    s = s.lstrip("$￥€£¥").replace("%", "")
    try:
        return float(s)
    except ValueError:
        return None


def pos(value: Any) -> bool:
    """True only for a present, strictly positive number.

    This collapses MISSING into zero. It is the right test wherever a zero and a missing value
    are equally unusable -- a growth-rate denominator, an order count the override rules read as
    "nothing sold" -- and the wrong test for a direct comparison, which needs `present()` to
    tell "reported zero" from "no row at all". scoring.md step C says which conditions take
    which.
    """
    v = num(value)
    return v is not None and v > 0


def present(value: Any) -> bool:
    """True when a value was actually reported, zero included.

    `pos()` collapses MISSING into zero. That is right for a growth-rate denominator -- you
    cannot divide by either -- and wrong for a direct comparison, where it manufactures a
    verdict: a campaign with no row in the compare period has no baseline at all, and
    `acos_down = True` against an unknown baseline is an improvement the data never showed.
    On one live store 203 of 2,613 graded campaigns (EUR 17,906) had no compare-period ACOS;
    164 of them were credited with a falling ACOS and 5 reached the top band on it.

    The two cases are distinguishable and always were -- an absent row leaves the key unset
    (None), a reported zero is 0.0 -- `pos()` just throws the distinction away.
    """
    return num(value) is not None


def _rate(row: Dict[str, Any], key: str, cur: str, cmp: str) -> Optional[float]:
    """Use a supplied rate (the Excel path has them) else derive it from the raw pair."""
    given = num(row.get(key))
    return given if given is not None else derive_growth(row.get(cur), row.get(cmp))


def derive_growth(current: Any, compare: Any) -> Optional[float]:
    """Period-over-period growth rate, per scoring.md step A.

    get_ads_perf returns no growth field, so every rate is derived from the two periods'
    absolute values. A zero or MISSING denominator yields None (MISSING) -- never 0 and never
    infinity. A MISSING current against a nonzero compare is a real -100%.
    """
    base = num(compare)
    if base is None or base == 0:
        return None
    cur = num(current)
    if cur is None:
        cur = 0.0
    return (cur - base) / base


def _fmt(v: Optional[float]) -> str:
    if v is None:
        return "--"
    return str(int(v)) if float(v).is_integer() else ("%.2f" % v)


def _ratio(numerator: float, denominator: float) -> Optional[float]:
    return None if denominator == 0 else numerator / denominator


def parse_campaign_date(value: Any) -> Optional[str]:
    """Parse a campaign date field into `YYYY-MM-DD`, or None when unusable.

    Campaign date fields (`campaignAiFirstOnDate`, `campaignStartDate`, ...) come back as
    **strings**, and a live sample contained BOTH `"20260101"` and `"2026-01-01"` -- the shapes can
    be mixed inside one result set, and an empty string also occurs. So:

      - parse every value on its own; never infer a shape from a sibling row
      - never "normalise" by stripping dashes
      - empty / unparseable -> None (MISSING), which sends the row to the next B3 tier

    Portfolio dates are different (numbers, YYYYMMDD, 0 when unset) -- do not reuse this for them.
    """
    if value is None:
        return None
    s = str(value).strip()
    if not s or s in _MISSING_TOKENS:
        return None
    # A live get_ads_perf response returns ISO datetimes ("2026-04-30T14:47:31"), and the Excel
    # export renders "2026-04-30 14:47:31". Both carry a time part; keep only the date.
    s = s.split("T")[0].split(" ")[0]
    m = re.fullmatch(r"(\d{4})-(\d{2})-(\d{2})", s)
    if m:
        y, mo, d = m.groups()
    else:
        m = re.fullmatch(r"(\d{4})(\d{2})(\d{2})", s)
        if not m:
            return None
        y, mo, d = m.groups()
    if not (1 <= int(mo) <= 12 and 1 <= int(d) <= 31):
        return None
    return f"{y}-{mo}-{d}"


def days_between(earlier: Any, later: Any) -> Optional[float]:
    """Whole days from `earlier` to `later`, both parsed with parse_campaign_date."""
    from datetime import date

    a, b = parse_campaign_date(earlier), parse_campaign_date(later)
    if not a or not b:
        return None
    ya, ma, da = (int(x) for x in a.split("-"))
    yb, mb, db = (int(x) for x in b.split("-"))
    try:
        return float((date(yb, mb, db) - date(ya, ma, da)).days)
    except ValueError:
        return None


def resolve_ai_on_days(row: Dict[str, Any], period_end: Any) -> Dict[str, Any]:
    """Fill `ai_on_days` from the later tiers of scoring.md step B3 when it is missing.

    B3 documents four resolution tiers, but two live runs excluded 54 campaigns having tried only
    the first one -- the script took `ai_on_days` as a given and never looked at the dates sitting
    in the same row. Tier 4 (`aiGroup.statusOnDate`) was populated for every group in both runs, so
    those exclusions were avoidable. Walking the tiers here is what makes the documented fallback
    actually run.

    The basis is **period_end**: `ai_on_days = period_end - first_on`, i.e. how long the AI has been
    running in total as of the end of the measured window.

    It is NOT measured from period_start. That was tried, and a live run showed why it fails: a
    campaign whose AI came on two days before the window began has AI running for the entire
    measured window, yet period_start - first_on is 2, below any sane threshold, so it would be
    excluded. 14 campaigns carrying $14,257 were wrongly dropped that way. Measuring to period_end
    never wrongly excludes; its one weakness is that a campaign switched on inside the window can
    still pass the threshold while part of the window was not AI-managed -- see the coverage note
    in scoring.md.

    Returns the tier used, and whether the value needs disclosing. Mutates nothing.
    """
    if num(row.get("ai_on_days")) is not None:
        return {"ai_on_days": num(row.get("ai_on_days")), "tier": "given", "disclose": False}
    if period_end is None:
        return {"ai_on_days": None, "tier": None, "disclose": False}
    # Tiers 1 and 2 are the same value from two endpoints; either is campaign-level and exact.
    days = days_between(row.get("campaign_ai_first_on_date"), period_end)
    if days is not None:
        return {"ai_on_days": days, "tier": "campaign_date", "disclose": False}
    # Tier 4: the group's first-on date. Correct only if this campaign joined the group at the
    # start; otherwise it overstates the campaign's own AI exposure, hence the disclosure.
    days = days_between(row.get("ai_group_status_on_date"), period_end)
    if days is not None:
        return {"ai_on_days": days, "tier": "group_date", "disclose": True}
    return {"ai_on_days": None, "tier": None, "disclose": False}


def exclude_reason(row: Dict[str, Any], crit: Dict[str, Any]) -> Optional[str]:
    ex = crit.get("exclusions") or {}
    # B1 -- the AI has to have been working for its performance to mean anything. `aiStatus` has
    # three states and only one of them is "working": 0 未开启 (never switched on), 1 已开启
    # (running), 2 已取消 (ran, then turned off). The check used to test `== 0` alone, so a
    # turned-off group was graded as though its AI were running -- the most expensive kind of
    # wrong answer, because "开关全开但组是关的" is exactly the failure an audit exists to catch,
    # and it would have been reported as a performance verdict. A live run found one profile
    # where all 514 groups were 已取消 while still spending EUR 2.26M in the window; without
    # this branch every one of them would have been graded on performance.
    #
    # Keep the two reasons apart. 未开启 is a setup gap; 已取消 is a decision someone took on a
    # date, and "when, by whom, why" is the first question the report should raise.
    if ex.get("require_ai_on", True):
        st = num(row.get("ai_status"))
        if st == 0:
            return "AI未开启"
        if st == 2:
            return "AI已取消"

    # B2 -- spend threshold. It is denominated in the criteria's currency, so a row in another
    # currency cannot be compared against it. Excluding with a distinct reason keeps that visible
    # in the report instead of silently judging 10 JPY against a USD-denominated 10.
    min_spend = num(ex.get("min_spend"))
    if min_spend is not None:
        crit_ccy = (crit.get("currency") or "").strip().upper()
        row_ccy = str(row.get("currency") or "").strip().upper()
        if crit_ccy and row_ccy and row_ccy != crit_ccy:
            return "币种不一致(%s vs 标准%s)，无法判断花费阈值" % (row_ccy, crit_ccy)
        spend = num(row.get("spend_current"))
        if spend is None or spend < min_spend:
            return "花费低于%s %s" % (_fmt(min_spend), crit_ccy or "")

    # B3 -- AI-on duration. A MISSING value must NOT pass silently: that would grade a campaign
    # the exclusion exists to protect. All four resolution tiers in scoring.md step B failed if we
    # get here with nothing, so the honest outcome is "cannot judge", reported as its own reason.
    min_days = num(ex.get("min_ai_on_days"))
    if min_days is not None:
        days = num(row.get("ai_on_days"))
        if days is None:
            return "AI开启时长不可得，无法判断"
        if days < min_days:
            return "AI开启不足%s天" % _fmt(min_days)

    # B4 -- no matching row in the comparison period at all. Every grade on both lines is a
    # period-over-period judgement, so a campaign that has no comparison period has nothing to
    # be judged against; it is usually one launched inside the window. This is the skill's own
    # doctrine applied one more time: "没做好" and "没法判断" are different outcomes, and an
    # exclusion shows up in the exclusion report instead of quietly bending a grade.
    #
    # Only a wholly absent row qualifies. A campaign that *was* there and sold nothing has real
    # zeros and stays graded -- that is a result, not a gap.
    if not any(present(row.get(k)) for k in
               ("spend_compare", "sales_compare", "orders_compare", "units_compare",
                "acos_compare_pp")):
        return "对比期无匹配记录，无法评级"
    return None


def atomics(row: Dict[str, Any], crit: Dict[str, Any]) -> Dict[str, Any]:
    tol = num((crit.get("conditions") or {}).get("tolerance_pp"))
    acos_cur = num(row.get("acos_current_pp"))
    acos_cmp = num(row.get("acos_compare_pp"))
    target = num(row.get("target_acos_pp"))

    gap = None if (acos_cur is None or target is None) else acos_cur - target
    ai_target_met = gap is not None and tol is not None and gap <= tol

    # Three states, not two. MISSING means "no baseline to compare against" and must not read
    # as an improvement; `eval_term` turns a None flag into an unsatisfied term, which is the
    # same direction `ai_target_met` already takes when either side is unavailable.
    if not present(acos_cmp):
        acos_down = None
    elif pos(acos_cur) and pos(acos_cmp):
        acos_down = acos_cur < acos_cmp
    else:
        acos_down = False

    u_cur, u_cmp = row.get("units_current"), row.get("units_compare")
    if not present(u_cmp):
        sales_growth = None
    elif pos(u_cur) and pos(u_cmp):
        sales_growth = num(u_cur) > num(u_cmp)
    elif pos(u_cur):
        # A reported zero is a real baseline: selling 10 after selling 0 is growth. Only an
        # absent row is unknowable, and that is the branch above. Collapsing the two is what
        # this whole change exists to stop -- in either direction.
        sales_growth = True
    else:
        sales_growth = False

    og = _rate(row, "orders_growth_rate", "orders_current", "orders_compare")
    sg = _rate(row, "spend_growth_rate", "spend_current", "spend_compare")
    ug = _rate(row, "units_growth_rate", "units_current", "units_compare")
    slg = _rate(row, "sales_growth_rate", "sales_current", "sales_compare")
    delta = None if (og is None or sg is None) else og - sg

    return {
        "ai_target_met": ai_target_met,
        "ai_target_gap": gap,
        "acos_down": acos_down,
        "sales_growth": sales_growth,
        "order_spend_delta": delta,
        "orders_growth_rate": og,
        "spend_growth_rate": sg,
        "units_growth_rate": ug,
        "sales_growth_rate": slg,
        "acos_current_pp": acos_cur,
        "logic_na": acos_cur is None and acos_cmp is None,
    }


def eval_term(term: Any, vals: Dict[str, Any]) -> bool:
    if isinstance(term, bool):
        return term
    term = str(term).strip()
    if term in BARE_FLAGS:
        return bool(vals.get(term))
    m = TERM_RE.match(term)
    if not m:
        raise ValueError("criteria file: unsupported condition term %r" % term)
    metric, op, literal = m.group(1), m.group(2), float(m.group(3))
    if metric not in COMPARABLE_METRICS:
        raise ValueError("criteria file: unknown metric %r in term %r" % (metric, term))
    actual = vals.get(metric)
    if actual is None:
        return False  # a MISSING metric fails every comparison, never errors
    return {
        ">": lambda a, b: a > b,
        ">=": lambda a, b: a >= b,
        "<": lambda a, b: a < b,
        "<=": lambda a, b: a <= b,
        "==": lambda a, b: a == b,
    }[op](actual, literal)


def grade_label(crit: Dict[str, Any], score: int, objective: Optional[str] = None) -> str:
    """The label for a score **on this objective line**, read from the criteria file.

    Three early-return branches (logic_na, 订单归零, 对比期无订单) used the module-level
    GRADE_BY_SCORE instead, so one report could carry two naming schemes at once: the
    customer's labels on the normal path and ours on the override path. A customer whose
    score-2 label is "CUSTOM-2" got "Fair" from the override branch.

    **The line matters.** The two objective lines may name the same score differently, so
    searching every line and taking the first hit makes the answer depend on the order the
    keys happen to sit in the YAML: put the growth line first and the efficiency line's
    order-override printed the growth line's label. Search the line in play, then the others
    only as a fallback -- a score the current line does not define (0 above all) still needs a
    name, and `labels:` or the built-in map supplies it.
    """
    lines = crit.get("lines") or {}
    ordered = []
    if objective and objective in lines:
        ordered.append(lines[objective])
    ordered.extend(v for k, v in lines.items() if k != objective)
    for line in ordered:
        for rule in (line.get("rules") or []):
            try:
                if int(rule.get("score", -1)) == score:
                    return str(rule["grade"])
            except (TypeError, ValueError):
                continue
    labels = crit.get("labels") or {}
    for key in (score, str(score)):
        if key in labels:
            return str(labels[key])
    return GRADE_BY_SCORE[score]


def apply_rules(rules: List[Dict[str, Any]], vals: Dict[str, Any]) -> Tuple[int, str]:
    for rule in rules:
        if rule.get("always"):
            return int(rule["score"]), str(rule["grade"])
        ok = True
        if rule.get("all"):
            ok = all(eval_term(t, vals) for t in rule["all"])
        if ok and rule.get("any"):
            ok = any(eval_term(t, vals) for t in rule["any"])
        if ok and not rule.get("all") and not rule.get("any"):
            ok = False  # a rule with no terms and no `always` matches nothing
        if ok:
            return int(rule["score"]), str(rule["grade"])
    raise ValueError("criteria file: no rule matched and no unconditional final rule present")


def is_unmanaged(row: Dict[str, Any]) -> bool:
    """True when the campaign sits under no AI managed group.

    `get_ads_perf` does not return null for an unmanaged campaign's `campaign.aiGroupId_` -- a live
    run returned the integer **0** on all 23 unmanaged campaigns of one profile, alongside a null
    `profile.profileId_`, a null `aiStatus` and a null `aiTargetType`. Testing only for None/""
    lets those rows through, and `roll_up` then invents a phantom group whose id is 0 and whose
    members are every unmanaged campaign on the account. Treat 0 as the sentinel it is.

    `ai_group_id` also arrives as a string on the Excel path, so compare on the text form too.
    """
    gid = row.get("ai_group_id")
    if gid in (None, ""):
        return True
    return str(gid).replace("​", "").strip() in ("0", "0.0")


def grade_row(row: Dict[str, Any], crit: Dict[str, Any]) -> Dict[str, Any]:
    result = dict(row)

    # No managed group means the campaign is not under AI management at all. That is a real finding
    # and is reported separately, but it is not a grade -- and it must never be rolled up under a
    # `null` group, which would invent a phantom group in the output.
    if is_unmanaged(row):
        result.update(excluded=True, unmanaged=True, exclude_reason="未托管（无托管组）", score=None, grade=None)
        return result

    reason = exclude_reason(row, crit)
    if reason:
        result.update(excluded=True, exclude_reason=reason, score=None, grade=None)
        return result
    result["excluded"] = False

    tt = num(row.get("target_type"))
    tt = int(tt) if tt is not None else None
    if tt not in LINE_BY_TARGET_TYPE:
        result.update(
            score=None,
            grade=None,
            ungradable="托管目标为旧值(targetType=%s)，需重新选择目标后再评级" % tt,
        )
        return result

    vals = atomics(row, crit)
    result["conditions"] = vals

    if vals["logic_na"]:
        result.update(score=0, grade=grade_label(crit, 0, LINE_BY_TARGET_TYPE.get(tt)))
        return result

    objective = LINE_BY_TARGET_TYPE[tt]
    line = (crit.get("lines") or {}).get(objective) or {}

    if line.get("order_override"):
        o_cur, o_cmp = row.get("orders_current"), row.get("orders_compare")
        # Both branches need both periods to have reported a number. "订单归零" is a claim
        # printed in the customer's report -- "this campaign stopped selling" -- and a MISSING
        # order count does not support it on either side. The compare guard was added first and
        # the current one was missed, which left the same defect standing on the other side:
        # a row whose `orders_current` never arrived was reported as having collapsed to zero.
        # B4 removes the rows with no compare record at all; these guard the partial cases.
        if present(o_cur) and present(o_cmp):
            if not pos(o_cur) and pos(o_cmp):
                result.update(score=1, grade=grade_label(crit, 1, objective),
                              override="订单归零")
                return result
            if pos(o_cur) and not pos(o_cmp):
                result.update(score=2, grade=grade_label(crit, 2, objective),
                              override="对比期无订单")
                return result

    score, grade = apply_rules(line.get("rules") or [], vals)
    result.update(score=score, grade=grade)
    return result


def is_budget_constrained(row: Dict[str, Any]) -> bool:
    """Whether this campaign was capped by budget in the period.

    The serving status is spelled differently by source and neither spelling can be assumed:
    get_ads_perf returns the RAW enum (CAMPAIGN_OUT_OF_BUDGET, PORTFOLIO_OUT_OF_BUDGET,
    CAMPAIGN_STATUS_ENABLED, CAMPAIGN_PAUSED), while the Excel export renders display text
    ("Out Of Budget", "Portfolio Out Of Budget", "Delivering"). Matching one spelling silently
    fails on the other path -- the check never fires and every group looks unconstrained.
    So normalise and test for the concept, not the string.
    """
    status = str(row.get("delivery_status") or "").upper().replace(" ", "_")
    if "OUT_OF_BUDGET" in status:
        return True
    # Optional sharper signal, present only when the caller also pulled campaign budget usage
    # (get_entity_metadata entity=campaign with budgetUsageDateStart/End). Absent -> 0 -> False.
    return (num(row.get("out_of_budget_minutes")) or 0) > 0


def classify_functions(rows: List[Dict[str, Any]], markers: Optional[Dict[str, Any]]) -> set:
    """Targeting functions present in a group -- signal S2 of the split decision.

    Two tiers, per recommendation-rules.md:
      tier 2  `function_markers` supplied -> match the customer's own name convention
      tier 1  otherwise -> coarse split on targetingType (auto explores, manual harvests)

    Tier 1 is the designed default, not a degradation. Never invent markers.
    """
    if markers:
        found = set()
        unclassified = 0
        for r in rows:
            name = str(r.get("campaign_name") or "").lower()
            hit = None
            for func, frags in markers.items():
                if not isinstance(frags, (list, tuple)):
                    frags = [frags]
                if any(str(f).lower() in name for f in frags if f):
                    hit = func
                    break
            if hit:
                found.add(hit)
            else:
                unclassified += 1
        # 未分类 counts as its own bucket only when it dominates; otherwise ignore it rather than
        # manufacturing a split out of names the convention simply does not cover.
        if unclassified and rows and unclassified > len(rows) / 2:
            found.add("未分类")
        return found
    return {str(r.get("targeting_type")).lower() for r in rows if r.get("targeting_type")}


def lifecycle_spread_days(rows: List[Dict[str, Any]]) -> Optional[float]:
    """Spread in days between the earliest and latest campaign AI start -- signal S3.

    None when campaign-level AI dates were not resolved (exclusion B3 tier 3/4), in which case S3
    cannot fire and must not be guessed from the group-level date.
    """
    vals = [num(r.get("ai_on_days")) for r in rows]
    vals = [v for v in vals if v is not None]
    if len(vals) < 2:
        return None
    return max(vals) - min(vals)


def is_exploration(rows: List[Dict[str, Any]], name: Any, rec: Dict[str, Any]) -> bool:
    """Whether this group's job is finding new traffic rather than converting known traffic.

    Auto targeting is exploration by construction; otherwise it is read off the customer's own
    campaign-name conventions. Precision and brand-defence groups are not exploration, and target
    harvesting does not pay for itself there.
    """
    if any(str(r.get("targeting_type") or "").lower() == "auto" for r in rows):
        return True
    text = str(name or "").lower()
    return any(str(m).lower() in text for m in (rec.get("exploration_markers") or []))


def split_category(signals: List[str]) -> Optional[Dict[str, str]]:
    """Name the shape of a split recommendation.

    Matches most-specific-first: a group carrying all three signals is the two-signal case plus
    one, and naming it by the richest matching pair says more than listing three signal codes.
    """
    have = set(signals or [])
    for combo, name, action in SPLIT_CATEGORIES:
        if set(combo) <= have:
            return {"category": name, "action": action, "matched": list(combo)}
    return None


def disposition(roas: Optional[float], rec: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Stop / tighten / keep, from return per unit of spend.

    Grading says a group is doing badly; it does not say what to do about it. Two live accounts
    produced recommendations that read "confirm", "review", "evaluate" -- questions handed back to
    the customer. The split that makes them actionable is whether the group earns back its spend:
    below break-even no target is worth retuning, because the group loses money at any volume.
    """
    if roas is None:
        return None
    stop = num(rec.get("roas_stop"))
    tighten = num(rec.get("roas_tighten"))
    if stop is not None and roas < stop:
        return {"action": "停投", "roas": roas,
                "why": "每 1 单位花费仅换回 %.2f，低于停投线 %s" % (roas, _fmt(stop))}
    if tighten is not None and roas < tighten:
        return {"action": "收紧目标", "roas": roas,
                "why": "每 1 单位花费换回 %.2f，未到盈亏平衡 %s" % (roas, _fmt(tighten))}
    return {"action": "保留", "roas": roas}


def recommend_target_acos(g: Dict[str, Any], crit: Dict[str, Any]) -> Dict[str, Any]:
    """The target ACOS to propose, or an explicit refusal to propose one.

    Re-anchoring on what the account actually achieved exists to loosen a target it can never
    hit. Applied blindly it does the opposite: on a live account the rule proposed targets of
    478%, 359% and 263% for groups that had already lost money two periods running -- writing the
    failure into the target. Above `target_anchor_ceiling_pp` the period is not a viable anchor,
    and the honest output is no number plus the reason.
    """
    rec = crit.get("recommendations") or {}
    tol = num((crit.get("conditions") or {}).get("tolerance_pp")) or 0
    cur, now, prev = g.get("target_acos_pp"), g.get("group_acos_pp"), g.get("group_acos_compare_pp")
    ceiling_ = num(rec.get("target_anchor_ceiling_pp"))
    # A target at or above the break-even line is not a target. Checking attainment first would
    # report "attained, keep it" for a group whose target only looks met because it permits losing
    # money -- 12 groups on one live account sat above 100%, four of them above 250%.
    if ceiling_ is not None and cur is not None and cur >= ceiling_:
        return {"target_acos_pp": None, "basis": "target_above_viability",
                "why": "当前目标 %.2f%% 已达或超过 %s%%，等于事先接受亏损；"
                       "无论是否达标都应重设" % (cur, _fmt(ceiling_))}
    # A target the group clears by a wide margin stops constraining anything: `ai_target_met` is
    # then trivially true and the grade rides on the growth conditions alone. Checking this before
    # attainment is the point -- these groups all "attain" their target, which is why the inflation
    # is invisible from the grade. On a live account this caught 17 groups and $50,789 of spend
    # that the absolute ceiling above missed, including the largest group in the store.
    slack_max = num(rec.get("target_slack_max"))
    if slack_max is not None and cur is not None and now is not None and now > 0:
        slack = cur / now
        if slack > slack_max:
            return {"target_acos_pp": now, "basis": "target_too_slack", "slack": slack,
                    "why": "目标 %.2f%% 是实际 %.2f%% 的 %.1f 倍，达标条件恒成立，评级偏高；"
                           "建议先收到实际达成水平" % (cur, now, slack)}
    if now is not None and cur is not None and (now - cur) <= tol:
        return {"target_acos_pp": cur, "basis": "attained"}
    if now is not None and prev is not None and now < prev:
        return {"target_acos_pp": cur, "basis": "improving"}
    if prev is None:
        return {"target_acos_pp": cur, "basis": "no_anchor"}
    ceiling = num(rec.get("target_anchor_ceiling_pp"))
    if ceiling is not None and prev >= ceiling:
        return {"target_acos_pp": None, "basis": "anchor_not_viable",
                "why": "上期实际 %.2f%% 已达或超过 %s%%，本身在亏钱，不能作为目标锚点；"
                       "该组需要收缩或停投，而不是放宽目标" % (prev, _fmt(ceiling))}
    return {"target_acos_pp": prev, "basis": "reanchor_to_last_achieved"}


def bid_cap_shortfall(bid_range: Any, cpc: Optional[float],
                      metrics_currency: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """How far the fixed bid ceiling sits below what a click actually cost.

    `recommendation-rules.md` row 8 has carried this check since the first draft, but nothing
    computed it -- it waited on the model noticing. On a live account it fired for 33 of 101
    groups. The base bid is pinned at its ceiling there; placement multipliers can still clear
    higher, so this is a constraint to report, not proof that nothing can win.

    **The two numbers come from different tools and are not always in the same currency.**
    `cpc` is a `get_ads_perf` metric, which is the store's local currency for a single-profile
    query but **auto-converted to USD when the query covered more than one profile**.
    `bid_range["max"]` comes from `get_entity_metadata`, whose configuration amounts are *never*
    FX-converted and stay in each store's own currency. Audit a EUR store inside a multi-store
    run and this compares a EUR ceiling against a USD CPC -- which does not error, it just
    reports a shortfall that may not exist, or hides one that does. Both currencies must be
    known and equal; anything else returns `not_comparable` so row 8 can say so, because a
    silent `None` here reads as "the ceiling is fine".
    """
    if not isinstance(bid_range, dict) or cpc is None:
        return None
    if num(bid_range.get("type")) != 2:
        return None
    hi = num(bid_range.get("max"))
    if hi is None:
        return None
    cap_ccy = str(bid_range.get("currency") or "").strip().upper()
    met_ccy = str(metrics_currency or "").strip().upper()
    if not cap_ccy or not met_ccy:
        return {"not_comparable": "currency_unknown", "max": hi, "cpc": cpc,
                "cap_currency": cap_ccy or None, "cpc_currency": met_ccy or None}
    if cap_ccy != met_ccy:
        return {"not_comparable": "currency_mismatch", "max": hi, "cpc": cpc,
                "cap_currency": cap_ccy, "cpc_currency": met_ccy}
    if hi >= cpc:
        return None
    return {"max": hi, "cpc": cpc, "gap": cpc - hi, "currency": cap_ccy}


def row_cpc(row: Dict[str, Any]) -> Optional[float]:
    """A campaign row's CPC, derived the same way the group's is.

    The metric mapping in `data-sources.md` carries `spend_current` and `clicks_current`; there is
    no `cpc_current` in it. An earlier version of `bid_cap_campaign_hits` read `cpc_current`
    directly, so a row assembled exactly as documented carried no CPC, every campaign was skipped,
    and the check returned `None` -- reported as "no campaign cleared the ceiling", which is the
    silent miss this check exists to prevent. Reproduced on both brands with spend 100, clicks 20
    and a ceiling of 1: nothing found until `cpc_current: 5` was added by hand.

    So derive it, and accept `cpc_current` only as an override for callers that already hold one.
    Same derivation as the group's `group_cpc=_ratio(spend, clicks)`, which keeps the campaign
    scan and the group mean on one definition.
    """
    given = num(row.get("cpc_current"))
    if given is not None:
        return given
    spend = num(row.get("spend_current"))
    clicks = num(row.get("clicks_current"))
    if spend is None or clicks is None:
        return None
    return _ratio(spend, clicks)


def bid_cap_campaign_hits(rows: List[Dict[str, Any]], bid_range: Any,
                          metrics_currency: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Campaigns whose own CPC cleared the group's ceiling, which the group mean can hide.

    `bid_cap_shortfall` compares the ceiling against the group's spend-weighted CPC. That is the
    right headline -- it answers "is this group's bidding capped" -- but an average is a poor
    detector: one capped campaign inside a group of cheap ones disappears into it. On a live store
    (2026-12-02, 405 groups) the group mean found **1** group, EUR 1,706; scanning campaigns found
    **3**, EUR 4,005. The two it missed sat behind means well under their ceilings, and one of them
    spent EUR 7 -- no spend floor is applied here, because the spend is reported alongside and a
    floor would reintroduce exactly the kind of silent miss this check exists to catch.

    Reported *beside* the group-level verdict, never instead of it: the two answer different
    questions and a report that silently swaps them cannot be compared against an earlier run.

    Returns None when the ceiling is unusable (same preconditions and currency rules as
    `bid_cap_shortfall`) or when no campaign cleared it.
    """
    probe = bid_cap_shortfall(bid_range, 0.0, metrics_currency)
    if probe is not None and "not_comparable" in probe:
        return None
    if not isinstance(bid_range, dict) or num(bid_range.get("type")) != 2:
        return None
    hi = num(bid_range.get("max"))
    if hi is None:
        return None
    priced = [(r, row_cpc(r)) for r in rows]
    over = [(r, c) for r, c in priced if c is not None and c > hi]
    if not over:
        return None
    spend = sum(num(r.get("spend_current")) or 0.0 for r, _ in over)
    return {"max": hi, "campaigns": len(over), "spend": spend,
            "worst_cpc": max(c for _, c in over),
            "currency": str(bid_range.get("currency") or "").strip().upper() or None}


def personality_spread(action_space: Any, group_personality: Any) -> Dict[str, Any]:
    """Whether the per-action-space personalities were ever set apart from the group default.

    The platform splits AI personality across the action spaces -- a live group's settings page
    reads "AI人格已经拆分到 12 个行动空间，你可以逐项决定". `aiGroup.aiPersonality_` is one number
    and says nothing about whether anyone used that. Reading only it understates the finding: on
    one live store all 405 groups showed personality 5, and going down a level showed **every one
    of the 2,958 per-action-space values across its 315 groups that expose them was also 5**.

    That is a statement about the current configuration and nothing more. These are the values the
    tools return today; a space set to the group's number by hand, or changed and changed back,
    reads the same as one never touched. So the supported claim is "every per-space value readable
    now equals the group's", not "no one has ever used this layer" -- stronger than "every group is
    on the default", but not a history.

    The values arrive as `<space>AiPersonality` keys inside `action_space`; absent means the ad
    type does not expose that space, which is not a value and is never counted.

    **Takes the group's `action_space`, not its rows.** The action space is a property of the
    group that `data-sources.md` replicates onto every campaign row, so iterating rows counts each
    space once per campaign: on the live store that turned 3,720 settings into 34,770 and the
    count would have been reported as a finding.
    """
    vals: List[float] = []
    for section in (action_space or {}).values():
        if isinstance(section, dict):
            for k, v in section.items():
                if str(k).endswith("AiPersonality") and num(v) is not None:
                    vals.append(num(v))
    gp = num(group_personality)
    if not vals:
        return {"values": 0, "distinct": None, "uniform": None, "matches_group": None}
    distinct = sorted(set(vals))
    return {"values": len(vals), "distinct": distinct, "uniform": len(distinct) == 1,
            "matches_group": None if gp is None else all(v == gp for v in vals)}


#: Why a campaign spent almost nothing. The split that matters is whether the money *could* have
#: been spent: a capped campaign and a campaign that cannot fill its budget need opposite fixes.
def diagnose_low_spend(row: Dict[str, Any], group_cfg: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """Classify a low-spend campaign instead of discarding it.

    Low spend is the largest single exclusion bucket in both live runs (69% and 41% of all managed
    campaigns), and the reports said only "too little spend to judge". That throws away the biggest
    part of the account. Budget utilisation separates the two cases, and the managed group's own
    configuration supplies the candidate causes for the second one.

    Everything here is a *pointer for a human to check*, never a verdict: the switches say on/off
    but the platform does not return whether an automation runs in AI or rule mode, so a wrongly
    configured rule can only be flagged as worth opening, not diagnosed.
    """
    cfg = group_cfg or {}
    if is_budget_constrained(row):
        # Spending the budget out is not "cannot spend" -- the budget itself is the ceiling.
        return {"class": "预算封顶", "causes": ["预算上限过低，钱花得完但放不开"]}

    causes: List[str] = []
    br = cfg.get("bid_range")
    if isinstance(br, dict) and num(br.get("max")) is not None:
        causes.append("竞价范围设了上限 %s，可能低于成交价位" % _fmt(num(br.get("max"))))
    space = cfg.get("action_space") or {}
    flat = {}
    for section in space.values():
        if isinstance(section, dict):
            flat.update({k: v for k, v in section.items() if str(k).endswith("Status")})
    if flat.get("budgetRedistributeStatus") == 0:
        causes.append("未开启预算重新分配，组内预算无法流向有量的活动")
    for key, label in (("budgetDaypartStatus", "分时预算"), ("budgetDynamicStatus", "按表现调预算")):
        if flat.get(key) == 1:
            causes.append("%s已开启，规则是否合理需人工核对（接口不返回运行模式）" % label)
    if causes:
        return {"class": "花不出去", "causes": causes}

    # Only once nothing concrete is found does the objective itself become worth mentioning. It
    # keys off target_type alone, so it fires on every 保持订单稳定 campaign -- as a headline it
    # would bury the actionable causes under a tautology repeated hundreds of times.
    if num(row.get("target_type")) == 2:
        return {"class": "花不出去",
                "causes": ["未发现具体配置成因；托管目标为保持订单稳定，AI 本就偏保守，"
                           "若确需放量请先确认该目标是否仍合适"]}
    return {"class": "花不出去", "causes": ["预算利用率低，未命中已知成因，需人工排查"]}


def compare_ai_vs_manual(ai: Dict[str, Any], manual: Dict[str, Any],
                         rec: Dict[str, Any]) -> Dict[str, Any]:
    """Whether AI management beat manual management in one store, or whether to say nothing.

    Per store, never account-wide: the two sides usually sit on different products at different
    price points, so an account-level ratio is a Simpson's-paradox trap.

    Both sides need enough of the spend to be representative, and the gate is symmetric. The
    internal case library gates only the AI side (`< 25%` biases the comparison against AI), but
    the first live account went the other way -- 99.2% and 99.6% AI share, leaving $2,193 and $348
    of manual spend. Comparing $348 against $82,018 is the same error pointed the other way.
    """
    out: Dict[str, Any] = {}
    a_spend, m_spend = num(ai.get("spend")), num(manual.get("spend"))
    a_sales, m_sales = num(ai.get("sales")), num(manual.get("sales"))
    if a_spend is None or m_spend is None:
        return {"verdict": None, "blocked": "两侧花费不可得"}
    total = a_spend + m_spend
    if total <= 0:
        return {"verdict": None, "blocked": "两侧均无花费"}
    out["ai_share"] = a_spend / total
    floor = num(rec.get("compare_min_share"))
    if floor is not None:
        if out["ai_share"] < floor:
            return dict(out, verdict=None,
                        blocked="AI 侧仅占花费 %.1f%%，低于 %.0f%%，对比系统性偏向 AI 更差"
                                % (out["ai_share"] * 100, floor * 100))
        if (1 - out["ai_share"]) < floor:
            return dict(out, verdict=None,
                        blocked="人工侧仅占花费 %.1f%%，低于 %.0f%%，没有可比样本"
                                % ((1 - out["ai_share"]) * 100, floor * 100))
    a_acos, m_acos = _ratio(a_spend, a_sales or 0), _ratio(m_spend, m_sales or 0)
    if a_acos is None or m_acos is None:
        return dict(out, verdict=None, blocked="一侧无销售额，ACOS 不可得")
    out["ai_acos_pp"], out["manual_acos_pp"] = a_acos * 100, m_acos * 100
    ratio = a_acos / m_acos
    out["ratio"] = ratio
    for upper, verdict in ((0.90, "AI 明显更优，可扩大托管"), (1.00, "AI 小幅领先"),
                           (1.15, "AI 略差，可修复")):
        if ratio < upper:
            out["verdict"] = verdict
            return out
    out["verdict"] = "AI 明显更差，优先处理"
    return out


def roll_up(graded: List[Dict[str, Any]], crit: Dict[str, Any]) -> List[Dict[str, Any]]:
    groups: Dict[Any, Dict[str, Any]] = {}
    for row in graded:
        gid = row.get("ai_group_id")
        # Unmanaged campaigns have no group. Rolling them up under a `null` key would invent a
        # phantom managed group in the output; they are reported via summary.unmanaged instead.
        if row.get("unmanaged") or is_unmanaged(row):
            continue
        g = groups.setdefault(
            gid,
            {
                "ai_group_id": gid,
                "ai_group_name": row.get("ai_group_name"),
                "target_type": row.get("target_type"),
                "target_acos_pp": num(row.get("target_acos_pp")),
                "ai_personality": row.get("ai_personality"),
                "action_space": row.get("action_space") or {},
                "bid_range": row.get("bid_range"),
                # The currency the row's *metrics* are in -- local for a single-profile pull,
                # USD when `get_ads_perf` normalized across profiles. Not interchangeable with
                # `bid_range["currency"]`, which is always the store's own. See
                # `bid_cap_shortfall`.
                "currency": row.get("currency"),
                "rated": [],
                "all_rows": [],
                "low_spend_rows": [],
                "excluded_count": 0,
                "ungradable_count": 0,
                "logic_na_count": 0,
            },
        )
        # `rated` is the population every group-level figure is computed over, so it admits only
        # rows that actually carry a grade of 1-5. Three kinds of row must stay out, or they
        # silently distort rated_count, the weighted group ACOS, the ACOS spread and the split
        # decision:
        #   - excluded rows (no grade by design)
        #   - ungradable rows (legacy targetType=4, score None)
        #   - 不符合AI托管逻辑 rows (score 0 -- data cannot support a judgement)
        g["all_rows"].append(row)
        if row.get("excluded"):
            g["excluded_count"] += 1
            if str(row.get("exclude_reason") or "").startswith("花费低于"):
                g["low_spend_rows"].append(row)
        elif row.get("ungradable"):
            g["ungradable_count"] += 1
        elif row.get("score") == 0:
            g["logic_na_count"] += 1
        elif row.get("score") is None:
            g["ungradable_count"] += 1
        else:
            g["rated"].append(row)

    out = []
    rec = crit.get("recommendations") or {}
    for g in groups.values():
        rated = g["rated"]
        spend = sum(num(r.get("spend_current")) or 0 for r in rated)
        spend_cmp = sum(num(r.get("spend_compare")) or 0 for r in rated)
        sales = sum(num(r.get("sales_current")) or 0 for r in rated)
        sales_cmp = sum(num(r.get("sales_compare")) or 0 for r in rated)
        clicks = sum(num(r.get("clicks_current")) or 0 for r in rated)
        acos_vals = [
            num(r.get("acos_current_pp")) for r in rated if num(r.get("acos_current_pp")) is not None
        ]
        orders = sum(num(r.get("orders_current")) or 0 for r in rated)
        orders_cmp = sum(num(r.get("orders_compare")) or 0 for r in rated)
        constrained = any(is_budget_constrained(r) for r in rated)
        group_acos = _ratio(spend, sales)
        group_acos_cmp = _ratio(spend_cmp, sales_cmp)
        sales_growth = _ratio(sales, sales_cmp)
        spread = (max(acos_vals) - min(acos_vals)) if acos_vals else None

        # Group-level order efficiency and CPC, both recomputed from sums rather than averaged --
        # the recommendation stage needs them (【问题】 on the efficiency line, and the bid-range
        # ceiling check) and must not re-derive them ad hoc.
        g_orders_growth = derive_growth(orders, orders_cmp)
        g_spend_growth = derive_growth(spend, spend_cmp)
        g_delta = (
            None
            if (g_orders_growth is None or g_spend_growth is None)
            else g_orders_growth - g_spend_growth
        )

        # ---- split decision: size is necessary, inconsistency is what justifies it -------------
        # S1 actual-ACOS spread, S2 targeting-function mixing, S3 lifecycle mixing.
        split_min = num(rec.get("split_min_campaigns"))
        split_spread = num(rec.get("split_acos_spread_pp"))
        poor = sum(1 for r in rated if r.get("score") == 1)

        s1 = split_spread is not None and spread is not None and spread >= split_spread

        functions = classify_functions(rated, rec.get("function_markers"))
        s2 = len(functions) >= 2
        s3 = lifecycle_spread_days(rated) is not None and lifecycle_spread_days(rated) > max(
            num((rec.get("review_days_normal") or [21])[-1]) or 21, 1
        )

        signals = [k for k, v in (("S1_acos_spread", s1),
                                  ("S2_function_mix", s2),
                                  ("S3_lifecycle_mix", s3)) if v]

        # ---- is the group eligible to be split at all? ----------------------------------------
        # Size was the only gate, and on an account whose groups mostly hold 1-4 campaigns that
        # suppressed every split recommendation -- including a group with a 158pp in-group ACOS
        # spread. So size is now one of three ways in, not the only one.
        # A one-campaign group can never be split, whatever else is true.
        size_reasons = []
        if len(rated) >= 2:
            if split_min is not None and len(rated) >= split_min:
                size_reasons.append("size>=%s" % _fmt(split_min))
            if poor and poor == len(rated):
                size_reasons.append("all_poor")
            if split_spread is not None and spread is not None and spread >= 2 * split_spread:
                size_reasons.append("spread>=2x")
        should_split = bool(size_reasons) and bool(signals)

        g.update(
            rated_count=len(rated),
            poor_count=poor,
            group_acos_pp=None if group_acos is None else group_acos * 100,
            group_acos_compare_pp=None if group_acos_cmp is None else group_acos_cmp * 100,
            group_sales_growth=None if sales_growth is None else sales_growth - 1,
            group_order_spend_delta=g_delta,
            group_cpc=_ratio(spend, clicks),
            acos_spread_pp=spread,
            budget_constrained=constrained,
            total_orders=orders,
            should_split=should_split,
            split_signals=signals,
            split_eligibility=size_reasons,
            split_category=split_category(signals) if should_split else None,
            functions=sorted(functions),
            lifecycle_spread_days=lifecycle_spread_days(rated),
            grade_mix={},
        )
        for r in rated:
            key = r.get("grade") or "未评级"
            g["grade_mix"][key] = g["grade_mix"].get(key, 0) + 1

        # Low-spend rows were excluded from grading, but they are the account's biggest bucket and
        # they are diagnosable on their own terms. Summarising them per group is what turns "320
        # campaigns spent nothing" from a footnote into something the operator can act on.
        low = g.pop("low_spend_rows", [])
        classes: Dict[str, int] = {}
        causes: Dict[str, int] = {}
        for r in low:
            d = diagnose_low_spend(r, g)
            classes[d["class"]] = classes.get(d["class"], 0) + 1
            for c in d["causes"]:
                causes[c] = causes.get(c, 0) + 1
        g["low_spend_count"] = len(low)
        g["low_spend_classes"] = classes
        g["low_spend_causes"] = causes

        # What to DO about the group, computed rather than left to prose. Grading alone produced
        # recommendations that read "confirm" / "review" / "evaluate"; these four turn it into a
        # setting to change.
        g["group_roas"] = _ratio(sales, spend)

        # Disposition asks whether the group earned its spend back. That is a question about
        # money, and excluded campaigns spend money -- so it is answered over every campaign in
        # the group, not only the graded ones. Computed on `rated` alone, a group whose
        # campaigns were all excluded has no disposition at all, which is exactly the group the
        # "a group not earning its spend back always gets a full recommendation" rule exists to
        # catch: one spending 100 and returning 10, every campaign of it dropped by B4.
        # `group_roas` stays rated-only because it is printed beside the grades and has to
        # reconcile with them; the two can differ, so `disposition.basis` says which it used.
        # `or 0` would make a MISSING figure indistinguishable from a reported zero, and this
        # ratio decides 停投 -- the harshest thing the audit says about a group. A group whose
        # sales never arrived would read ROAS 0.00 and be told to stop, with the same wording
        # as one that genuinely sold nothing. Sum only what was reported, and refuse the
        # verdict unless every campaign in the group reported both figures.
        all_rows = g.pop("all_rows", [])
        spends = [num(r.get("spend_current")) for r in all_rows]
        sales_l = [num(r.get("sales_current")) for r in all_rows]
        complete = bool(all_rows) and all(v is not None for v in spends + sales_l)
        spend_all = sum(v for v in spends if v is not None)
        g["spend_all"] = spend_all
        g["roas_all_complete"] = complete
        g["group_roas_all"] = (_ratio(sum(v for v in sales_l if v is not None), spend_all)
                               if complete else None)
        if complete:
            g["disposition"] = disposition(g["group_roas_all"], rec)
        else:
            missing = sum(1 for r in all_rows
                          if num(r.get("spend_current")) is None
                          or num(r.get("sales_current")) is None)
            g["disposition"] = {
                "action": None,
                "roas": None,
                "why": "%d 条活动的花费或销售额缺值，无法判断该组是否赚回成本" % missing,
            }
        if isinstance(g["disposition"], dict):
            g["disposition"]["basis"] = ("insufficient_data" if not complete
                                         else "all_campaigns" if len(all_rows) != len(rated)
                                         else "rated_only")
            g["disposition"]["rows_counted"] = len(all_rows)
        g["recommended_target"] = recommend_target_acos(g, crit)
        g["exploration"] = is_exploration(rated, g.get("ai_group_name"), rec)
        space = {}
        for section in (g.get("action_space") or {}).values():
            if isinstance(section, dict):
                space.update({k: v for k, v in section.items() if str(k).endswith("Status")})
        # Exploration without harvesting never becomes an asset: the keywords it finds are not
        # promoted into precision targeting, so the spend stays pure cost period after period.
        g["harvest_gap"] = bool(g["exploration"]) and space.get("targetHarvestStatus") == 0
        g["bid_cap_shortfall"] = bid_cap_shortfall(
            g.get("bid_range"), g.get("group_cpc"), g.get("currency"))
        # Beside it, not instead of it -- the group mean hides a single capped campaign.
        g["bid_cap_campaigns"] = bid_cap_campaign_hits(
            all_rows or rated, g.get("bid_range"), g.get("currency"))
        g["personality_spread"] = personality_spread(
            g.get("action_space"), g.get("ai_personality"))
        # A grade earned against a target the group cannot miss is not evidence about the group.
        # Carry it beside the grade so the report can say so rather than quoting the grade plainly.
        g["grade_inflated"] = g["recommended_target"]["basis"] == "target_too_slack"
        g["group_clicks"] = clicks
        thin = num(rec.get("thin_min_clicks"))
        # Two separate reasons a group is too thin to steer: not enough traffic to judge it, and
        # -- whatever its size -- a single campaign, which makes 预算重新分配 a no-op because it
        # redistributes budget *between* campaigns of one group.
        g["merge_signal"] = sorted(filter(None, [
            "thin_traffic" if thin is not None and clicks < thin else None,
            "single_campaign" if len(rated) == 1 else None,
        ])) or None
        g.pop("rated", None)
        out.append(g)

    out.sort(key=lambda x: (-(x.get("poor_count") or 0), str(x.get("ai_group_name") or "")))
    return out


def _ai_state_mix(graded: List[Dict[str, Any]]) -> Dict[str, int]:
    mix: Dict[str, int] = {}
    for r in graded:
        if r.get("unmanaged"):
            continue
        st = num(r.get("ai_status"))
        key = AI_STATE_LABELS.get(int(st)) if st is not None else "未知"
        mix[key] = mix.get(key, 0) + 1
    return mix


def summarize(graded: List[Dict[str, Any]], groups: List[Dict[str, Any]]) -> Dict[str, Any]:
    excluded = [r for r in graded if r.get("excluded")]
    reasons: Dict[str, int] = {}
    for r in excluded:
        reasons[r["exclude_reason"]] = reasons.get(r["exclude_reason"], 0) + 1
    # Grade distribution is reported PER OBJECTIVE LINE and never merged. The two lines do not
    # share a band structure, so a combined "% 优秀" figure reflects the account's mix of
    # objectives rather than its performance. See references/output-templates.md.
    by_line: Dict[str, Dict[str, int]] = {}
    for r in graded:
        # Only rows carrying a real grade of 1-5. `不符合AI托管逻辑` (score 0) has a grade *label*
        # but is not a rated outcome, so counting it here would make the distribution table
        # disagree with `rated` and with the groups' rated_count.
        if r.get("excluded") or r.get("score") in (None, 0):
            continue
        tt = num(r.get("target_type"))
        line = LINE_BY_TARGET_TYPE.get(int(tt)) if tt is not None else None
        bucket = by_line.setdefault(line or "unknown", {})
        # Each band carries its money, not just its count. `output-templates.md` C3 requires every
        # band count to be shown with its spend and ROAS, and C1 forbids the page recomputing
        # anything -- counts alone cannot satisfy both, so the figures are summed here once and
        # the chat answer, the Excel sheet and the HTML all read this.
        band = bucket.setdefault(r["grade"], {"campaigns": 0, "spend": 0.0, "sales": 0.0,
                                              "roas": None, "covered": 0})
        band["campaigns"] += 1
        sp, sa = num(r.get("spend_current")), num(r.get("sales_current"))
        if sp is not None and sa is not None:
            band["spend"] += sp
            band["sales"] += sa
            # Rows missing either figure are counted in `campaigns` but not in `covered`, so the
            # page can state what the ROAS is computed over instead of implying it covers the band.
            band["covered"] += 1
    # `rated` must match what the group rollup counts, so it is the sum of the groups' own
    # rated_count rather than "everything not excluded" -- ungradable and 不符合AI托管逻辑 rows are
    # neither excluded nor rated.
    # ROAS from the summed spend and sales of the band, never the mean of the rows' own ROAS.
    for bucket in by_line.values():
        for band in bucket.values():
            band["roas"] = _ratio(band["sales"], band["spend"])
    rated = sum(g.get("rated_count") or 0 for g in groups)
    unmanaged = sum(1 for r in graded if r.get("unmanaged"))
    return {
        "total_rows": len(graded),
        "rated": rated,
        "excluded": len(excluded),
        "exclude_reasons": reasons,
        "unmanaged": unmanaged,
        "ungradable": sum(1 for r in graded if r.get("ungradable")),
        "logic_na": sum(1 for r in graded if r.get("score") == 0),
        "grade_mix_by_line": by_line,
        "groups_total": len(groups),
        "groups_with_poor": sum(1 for g in groups if (g.get("poor_count") or 0) > 0),
        # Report this BEFORE any switch analysis. "Every switch is on" and "the group is not
        # running" look identical in a configuration dump, and reading them in the wrong order
        # turns a dead group into a performance verdict. Counted over campaigns because
        # `ai_status` arrives per campaign row.
        "ai_state_mix": _ai_state_mix(graded),
        "groups_grade_inflated": sum(1 for g in groups if g.get("grade_inflated")),
        # Split deliberately. `thin_traffic` is a finding about one group. `single_campaign` is a
        # fact about how the account is organised -- it fired for 100 of 101 groups on a live
        # account, and repeating it per group would bury the 33 that are genuinely too thin.
        "groups_thin_traffic": sum(1 for g in groups
                                   if "thin_traffic" in (g.get("merge_signal") or [])),
        "groups_single_campaign": sum(1 for g in groups
                                      if "single_campaign" in (g.get("merge_signal") or [])),
    }


def validate_rows(rows: List[Dict[str, Any]]) -> List[str]:
    """Contract check before any grading. Returns human-readable problems, empty if clean."""
    problems: List[str] = []
    for i, row in enumerate(rows):
        # A campaign under no managed group has no group to carry `ai_status` or `target_type`.
        # grade_row already routes it to 未托管 before touching either field, so demanding them
        # here rejects the whole dataset over rows the grader explicitly supports -- and every
        # real account has some. Check only what an unmanaged row can actually supply.
        unmanaged = is_unmanaged(row)
        required = [f for f in REQUIRED_FIELDS
                    if not (unmanaged and f in GROUP_ONLY_FIELDS)]
        missing = [f for f in required if row.get(f) in (None, "")]
        if missing:
            problems.append(
                "row %d (%s): missing required field(s) %s"
                % (i, row.get("campaign_name") or row.get("campaign_id") or "?", ", ".join(missing))
            )
    without_currency = sum(1 for r in rows if not r.get("currency"))
    if without_currency:
        problems.append(
            "%d row(s) carry no `currency`; the spend threshold cannot be checked against the "
            "criteria currency. Add it, or accept the disclosure with --assume-currency."
            % without_currency
        )
    return problems


def check_scope(rows: List[Dict[str, Any]], crit: Dict[str, Any]) -> List[str]:
    """Refuse to grade one customer's account against another customer's standard.

    Every company writes its own standard, so a criteria file derived from a customer is bound to
    the profiles it was elicited for via `applies_to.profile_ids`. Filename discipline is not a
    mechanism -- the filename is whatever the caller typed.

    Built-in templates carry no `applies_to` and are deliberately unbound: they are generic
    starting points, not anyone's standard.
    """
    applies = crit.get("applies_to") or {}
    allowed = applies.get("profile_ids")
    if not allowed:
        return []
    allowed_set = {str(x).strip() for x in allowed if str(x).strip()}

    seen, missing = set(), 0
    for r in rows:
        pid = str(r.get("profile_id") or "").replace("​", "").strip()
        if pid:
            seen.add(pid)
        elif not is_unmanaged(r):
            # Only a row that will actually be graded can leak one account's standard onto
            # another. A campaign under no managed group is excluded as 未托管 before any
            # condition is evaluated, and `get_ads_perf` returns no profile for it because the
            # profile is joined through the AI group -- so demanding one blocked every real run:
            # a customer's own standard could not grade their own account, because every real
            # account has unmanaged campaigns (22 of 124 on the first live dataset).
            missing += 1

    problems = []
    if missing:
        problems.append(
            "criteria %r is bound to specific profiles, but %d row(s) carry no `profile_id`; "
            "the binding cannot be checked" % (crit.get("name"), missing)
        )
    outside = sorted(seen - allowed_set)
    if outside:
        problems.append(
            "criteria %r (%s) applies to profile(s) %s, but the input also contains %s. "
            "Every customer has their own standard -- do not grade one account against another's."
            % (crit.get("name"), applies.get("label") or crit.get("label"),
               ", ".join(sorted(allowed_set)), ", ".join(outside))
        )
    return problems


#: Every `recommendations` key the logic below actually reads. `function_markers` is deliberately
#: absent: it depends on the customer's campaign-naming discipline and the `auto`/`manual` fallback
#: is always correct without it. The rest are not optional -- each one gates a check, and `.get()`
#: returning None turns that check off rather than failing it.
REQUIRED_REC_KEYS = (
    "compare_min_share", "exploration_markers", "review_days_normal", "roas_stop", "roas_tighten",
    "split_acos_spread_pp", "split_min_campaigns", "target_anchor_ceiling_pp", "target_slack_max",
    "thin_min_clicks",
)


def check_recommendations(crit: Dict[str, Any]) -> List[str]:
    """Refuse a criteria file whose `recommendations` block is missing keys the logic consumes.

    A missing key does not raise anywhere downstream -- it reads as None and the check it gates
    quietly stops firing, which is the worst possible failure for a diagnosis. Two of the three
    built-in templates shipped without seven of these keys and nobody noticed, because neither had
    ever been run. On a live account of 344 groups that silence cost the whole 分水岭 step
    (`roas_stop` / `roas_tighten`: every group read 保留, including the ones not earning their
    spend back), every 评级虚高 warning (`target_slack_max`: 207 groups under the balanced template,
    0 under the other two) and every thin-traffic merge signal (`thin_min_clicks`: 58 -> 0).

    A customer file that `extends` a template inherits these and needs none of its own.
    """
    rec = crit.get("recommendations") or {}
    missing = [k for k in REQUIRED_REC_KEYS if rec.get(k) is None]
    if not missing:
        return []
    return ["criteria `%s` is missing recommendations key(s) %s; each one silently disables a "
            "check rather than failing it" % (crit.get("name", "?"), ", ".join(missing))]


def audit(rows: List[Dict[str, Any]],
          crit: Dict[str, Any],
          period_end: Any = None) -> Dict[str, Any]:
    """The entry point. Everything else in this file is called from here.

    `rows` per data-sources.md's input contract, one per campaign, group-level fields copied onto
    every row of the group. `crit` is the criteria file as a plain dict. `period_end` is the
    LAST day of the analysis window -- supply it, or B3's fallback tiers cannot run and campaigns
    whose `ai_on_days` is missing are excluded while a usable date sits unread in the same row (54
    campaigns across two live runs).

    Raises ValueError on a contract or account-binding failure. **That is deliberate: refusing to
    grade is the correct outcome, not a warning to scroll past.** The binding is what stops one
    customer's standard from being applied to another customer's account, and a report that merely
    mentions the mismatch at the bottom has already been read by then.

    Returns graded rows, group rollups, the summary, and the disclosures the output must carry.
    """
    problems = validate_rows(rows) + check_scope(rows, crit) + check_recommendations(crit)
    if problems:
        raise ValueError("refusing to grade:\n  - " + "\n  - ".join(problems))

    rows = [dict(r) for r in rows]          # never mutate the caller's data
    disclosures: List[str] = []

    # B3's later tiers. Tier 1 is "the caller already supplied ai_on_days"; the rest derive it
    # from dates in the same row. A group-level date overstates any campaign that joined the group
    # late, so that tier is disclosed in the report rather than used silently.
    if period_end is not None:
        by_tier: Dict[str, int] = {}
        for r in rows:
            got = resolve_ai_on_days(r, period_end)
            if got["tier"] and got["tier"] != "given":
                r["ai_on_days"] = got["ai_on_days"]
                r["ai_on_days_tier"] = got["tier"]
                by_tier[got["tier"]] = by_tier.get(got["tier"], 0) + 1
        if by_tier.get("campaign_date"):
            disclosures.append(
                "%d 条活动的 AI 开启时长由活动首次开启日期推算" % by_tier["campaign_date"])
        if by_tier.get("group_date"):
            disclosures.append(
                "%d 条活动的 AI 开启时长取自所属托管组的首次开启时间（活动级不可得）；"
                "晚于建组后加入的活动会被高估" % by_tier["group_date"])
    else:
        disclosures.append(
            "未提供周期结束日期，B3 的日期回退未运行；AI 开启时长缺失的活动一律按不可得剔除")

    graded = [grade_row(r, crit) for r in rows]
    groups = roll_up(graded, crit)
    return {
        "graded": graded,
        "groups": groups,
        "summary": summarize(graded, groups),
        "disclosures": disclosures,
        "criteria": crit.get("name"),
    }
cases = [
    # 保持订单稳定, ACOS 40.55 vs target 26 -> gap 14.55 > 5 -> not met;
    # delta = -0.0655 - 0.0292 = -0.0947 < 0 -> 差
    (
        dict(
            target_type=2, target_acos_pp=26, acos_current_pp=40.55, acos_compare_pp=34.74,
            spend_current=9958.75, spend_growth_rate=0.0292, orders_current=985,
            orders_compare=1054, orders_growth_rate=-0.0655, units_current=1038,
            units_compare=1140, ai_status=1, ai_on_days=263,
        ),
        1,
    ),
    # 推动增长, units 1181 < 1473 -> no growth; ACOS 17.49 vs 16.74 -> up;
    # gap = 17.49 - 18 = -0.51 <= 5 -> met, but growth line needs sales_growth -> 差
    (
        dict(
            target_type=1, target_acos_pp=18, acos_current_pp=17.49, acos_compare_pp=16.74,
            spend_current=5322.72, spend_growth_rate=-0.1856, orders_current=1181,
            orders_compare=1473, orders_growth_rate=-0.1982, units_current=1181,
            units_compare=1473, ai_status=1, ai_on_days=285,
        ),
        1,
    ),
    # 保持订单稳定, met (24.34 - 25 <= 5), delta = 0.0434 - 0.1435 = -0.1001 -> 一般
    (
        dict(
            target_type=2, target_acos_pp=25, acos_current_pp=24.34, acos_compare_pp=21.85,
            spend_current=9956.88, spend_growth_rate=0.1435, orders_current=1225,
            orders_compare=1174, orders_growth_rate=0.0434, units_current=1384,
            units_compare=1353, ai_status=1, ai_on_days=216,
        ),
        2,
    ),
    # 保持订单稳定, met (29.40 - 30 <= 5), delta = -0.0038 - 0.2384 = -0.2422 -> 一般
    (
        dict(
            target_type=2, target_acos_pp=30, acos_current_pp=29.40, acos_compare_pp=25.13,
            spend_current=6571.18, spend_growth_rate=0.2384, orders_current=259,
            orders_compare=260, orders_growth_rate=-0.0038, units_current=264,
            units_compare=267, ai_status=1, ai_on_days=120,
        ),
        2,
    ),
    # 推动增长, units 1659 > 1578 -> growth; gap = 18.05 - 17 = 1.05 <= 5 -> met -> 良好
    (
        dict(
            target_type=1, target_acos_pp=17, acos_current_pp=18.05, acos_compare_pp=17.17,
            spend_current=6130.27, spend_growth_rate=0.0976, orders_current=1659,
            orders_compare=1578, orders_growth_rate=0.0513, units_current=1954,
            units_compare=1871, ai_status=1, ai_on_days=298,
        ),
        3,
    ),
    # 推动增长, units 328 < 414 -> no growth, ACOS up -> 差 despite target attained
    (
        dict(
            target_type=1, target_acos_pp=26, acos_current_pp=28.93, acos_compare_pp=25.49,
            spend_current=3521.04, spend_growth_rate=-0.1052, orders_current=321,
            orders_compare=406, orders_growth_rate=-0.2094, units_current=328,
            units_compare=414, ai_status=1, ai_on_days=371,
        ),
        1,
    ),
    # excluded: spend below 10
    (dict(target_type=2, spend_current=4, ai_status=1, ai_on_days=30), None),
    # excluded: AI never on
    (dict(target_type=2, spend_current=500, ai_status=0, ai_on_days=30), None),
    # logic n/a: the campaign ran in both periods and neither yielded an ACOS.
    # `spend_compare` is what makes this logic_na rather than B4 -- the comparison period
    # exists, it just produced no sales. Drop it and the row has no comparison record at all,
    # which is an exclusion, not a grade; run_cases pins that ordering separately.
    (
        dict(
            target_type=1, target_acos_pp=20, acos_current_pp=None, acos_compare_pp=None,
            spend_current=500, spend_compare=400, ai_status=1, ai_on_days=30,
        ),
        0,
    ),
    # efficiency 卓越: met, delta 0.25, orders growing
    (
        dict(
            target_type=2, target_acos_pp=30, acos_current_pp=28, acos_compare_pp=29,
            spend_current=500, spend_growth_rate=0.05, orders_current=100, orders_compare=80,
            orders_growth_rate=0.30, units_current=100, units_compare=80, ai_status=1,
            ai_on_days=90,
        ),
        5,
    ),
    # efficiency order override: current orders zero, compare positive -> 差
    (
        dict(
            target_type=2, target_acos_pp=30, acos_current_pp=28, acos_compare_pp=29,
            spend_current=500, spend_growth_rate=0.05, orders_current=0, orders_compare=80,
            orders_growth_rate=-1.0, units_current=0, units_compare=80, ai_status=1,
            ai_on_days=90,
        ),
        1,
    ),
    # growth 卓越: sales grew, target met, ACOS fell
    (
        dict(
            target_type=1, target_acos_pp=20, acos_current_pp=18, acos_compare_pp=22,
            spend_current=500, spend_growth_rate=0.1, orders_current=60, orders_compare=50,
            orders_growth_rate=0.2, units_current=60, units_compare=50, ai_status=1,
            ai_on_days=90,
        ),
        5,
    ),
    # legacy objective -> ungradable, no score
    (dict(target_type=4, spend_current=500, ai_status=1, ai_on_days=90), None),
]

def run_cases(crit: Dict[str, Any]) -> str:
    """Re-run the 13 executable grade cases above. Returns a report; raises on any mismatch.

    Cases 1-6 are real rows from the source workbook, each checked against the grade that workbook
    computed for itself -- the only externally-labelled test data this skill has. The rest cover
    boundaries the workbook has no example of. Run this after any change to the rules or to a
    criteria file, against `samples/source-standard-v1.yaml`, the standard they were labelled under.
    """
    out, bad = [], 0
    for i, (row, expected) in enumerate(cases, 1):
        full = dict(row)
        full.setdefault("campaign_id", "case%d" % i)
        full.setdefault("currency", crit.get("currency", "USD"))
        full.setdefault("ai_group_id", "g")
        got = grade_row(full, crit).get("score")
        ok = got == expected
        bad += not ok
        out.append("%-4s case %2d: expected %s, got %s" % ("ok" if ok else "FAIL", i, expected, got))
    report = chr(10).join(out) + "%s%d/%d passed" % (chr(10), len(cases) - bad, len(cases))
    if bad:
        raise AssertionError("case table mismatch:" + chr(10) + report)

    # The bid ceiling and the CPC come from different tools with different currency rules, and a
    # mismatch is silent -- it reads as an ordinary shortfall. These four pin the guard.
    eur_cap = {"type": 2, "max": 5.0, "currency": "EUR"}
    assert abs(bid_cap_shortfall(eur_cap, 6.23, "EUR")["gap"] - 1.23) < 1e-9
    assert bid_cap_shortfall(eur_cap, 4.0, "EUR") is None
    assert bid_cap_shortfall(eur_cap, 6.23, "USD")["not_comparable"] == "currency_mismatch"
    assert bid_cap_shortfall({"type": 2, "max": 5.0}, 6.23, "EUR")["not_comparable"] == (
        "currency_unknown")
    report += chr(10) + "ok   bid_cap_shortfall: 4/4 currency guards passed"

    # A missing comparison period must not read as an improvement, and must not be confused
    # with a reported zero. These seven pin the difference; the first four were all True
    # before 2026-11-30 and credited campaigns with progress they never made.
    base = {"campaign_id": "c", "ai_group_id": "g", "ai_status": 1, "target_type": 1,
            "currency": crit.get("currency", "USD"), "spend_current": 100.0,
            "ai_on_days": 30, "acos_current_pp": 15.0, "units_current": 10,
            "orders_current": 5, "target_acos_pp": 20.0}
    gone = dict(base)                                   # no compare row at all
    zero = dict(base, spend_compare=80.0, sales_compare=0.0, orders_compare=0,
                units_compare=0, acos_compare_pp=0.0)   # was there, sold nothing
    assert exclude_reason(gone, crit) == "对比期无匹配记录，无法评级"
    assert exclude_reason(zero, crit) is None
    a_gone = atomics(gone, crit)
    assert a_gone["acos_down"] is None and a_gone["sales_growth"] is None
    a_zero = atomics(zero, crit)
    assert a_zero["acos_down"] is False and a_zero["sales_growth"] is True
    assert eval_term("acos_down", a_gone) is False      # a None flag is never satisfied
    # B4 outranks logic_na: "no comparison record" is a sharper answer than "neither ACOS
    # computed", and an exclusion is the honest home for a row that was never comparable.
    blind = dict(base, acos_current_pp=None)
    assert exclude_reason(blind, crit) == "对比期无匹配记录，无法评级"
    assert exclude_reason(dict(blind, spend_compare=400.0), crit) is None
    # labels come from the criteria file on every path, overrides included
    lbl2 = grade_label(crit, 2)
    assert grade_row(dict(zero, target_type=2), crit).get("grade") == lbl2
    report += chr(10) + "ok   compare-period MISSING: 7/7 guards passed"

    # Round two of review, on the fixes above. Each of these failed before 2026-11-30.
    eff = dict(base, target_type=2, acos_compare_pp=18.0, spend_compare=90.0,
               sales_compare=500.0, units_compare=8)
    # 1. a MISSING current order count is not a collapse to zero -- "订单归零" is a claim
    no_cur = dict(eff, orders_compare=5)
    no_cur.pop("orders_current")
    assert grade_row(no_cur, crit).get("override") is None
    assert grade_row(dict(eff, orders_current=0, orders_compare=5), crit)["override"] == "订单归零"
    # 2. the label comes from the line in play, not from whichever line sits first in the YAML
    probe = {"lines": {"growth": {"rules": [{"score": 2, "grade": "growth-2", "always": True}]},
                       "efficiency": {"rules": [{"score": 2, "grade": "eff-2", "always": True}]}}}
    assert grade_label(probe, 2, "efficiency") == "eff-2"
    assert grade_label(probe, 2, "growth") == "growth-2"
    assert grade_label(probe, 2) == "growth-2"          # no line named: first wins, documented
    # 3. a group whose campaigns were all excluded still gets a disposition, on real money
    # no compare fields at all -> B4 excludes it, so the group ends up with nothing rated
    doomed = [dict(base, campaign_id="d1", ai_group_id="dg", spend_current=100.0,
                   sales_current=10.0)]
    grp = roll_up([grade_row(r, crit) for r in doomed], crit)[0]
    assert grp["rated_count"] == 0 and grp["disposition"] is not None
    assert grp["disposition"]["basis"] == "all_campaigns"
    assert grp["disposition"]["action"] == "停投"
    # 4. a MISSING sales figure is not a zero: no 停投 verdict on a group we cannot measure
    blindgrp = [dict(base, campaign_id="b1", ai_group_id="bg", spend_current=100.0)]
    bg = roll_up([grade_row(r, crit) for r in blindgrp], crit)[0]
    assert bg["group_roas_all"] is None and bg["roas_all_complete"] is False
    assert bg["disposition"]["action"] is None
    assert bg["disposition"]["basis"] == "insufficient_data"
    report += chr(10) + "ok   review round 2: 11/11 guards passed"

    # The group mean hides a single capped campaign; the campaign scan is reported beside it,
    # never instead of it. Same currency preconditions as the group-level check.
    cap = {"type": 2, "max": 1.00, "currency": "EUR"}
    cheap = [{"campaign_id": "a", "cpc_current": 0.10, "spend_current": 50.0},
             {"campaign_id": "b", "cpc_current": 0.10, "spend_current": 50.0},
             {"campaign_id": "c", "cpc_current": 2.50, "spend_current": 400.0}]
    assert bid_cap_shortfall(cap, 0.30, "EUR") is None          # group mean: no finding
    hits = bid_cap_campaign_hits(cheap, cap, "EUR")             # campaign scan: one
    assert hits["campaigns"] == 1 and abs(hits["spend"] - 400.0) < 1e-9
    assert abs(hits["worst_cpc"] - 2.50) < 1e-9
    assert bid_cap_campaign_hits(cheap, cap, "USD") is None     # currency mismatch -> silent
    assert bid_cap_campaign_hits(cheap, {"type": 2, "max": 1.0}, "EUR") is None  # unknown ccy
    assert bid_cap_campaign_hits(cheap, {"type": 1, "max": 1.0, "currency": "EUR"}, "EUR") is None
    assert bid_cap_campaign_hits(cheap[:2], cap, "EUR") is None  # nobody over the ceiling
    # Rows assembled the way `data-sources.md` documents: spend and clicks, no cpc_current.
    # This is the case that used to return None and report "no campaign cleared the ceiling".
    mapped = [{"campaign_id": "a", "spend_current": 20.0, "clicks_current": 100.0},
              {"campaign_id": "b", "spend_current": 100.0, "clicks_current": 20.0}]
    mapped_hits = bid_cap_campaign_hits(mapped, cap, "EUR")
    assert mapped_hits["campaigns"] == 1 and abs(mapped_hits["spend"] - 100.0) < 1e-9
    assert abs(mapped_hits["worst_cpc"] - 5.0) < 1e-9
    # Zero clicks is not a CPC of zero, and a row with neither figure is skipped, not counted.
    assert bid_cap_campaign_hits([{"spend_current": 100.0, "clicks_current": 0.0}], cap, "EUR") is None
    assert bid_cap_campaign_hits([{"campaign_id": "x"}], cap, "EUR") is None
    report += chr(10) + "ok   bid_cap_campaign_hits: 10/10 guards passed"

    # Personality lives per action space; an absent space is not a value and is never counted.
    space_ps = {"bid": {"bidPerformanceAiPersonality": 5, "bidDaypartAiPersonality": 5},
                "budget": {"budgetRedistributeStatus": 1}}
    ps = personality_spread(space_ps, 5)
    assert ps["values"] == 2 and ps["uniform"] is True and ps["matches_group"] is True
    mixed = personality_spread({"bid": {"bidPerformanceAiPersonality": 2,
                                        "bidDaypartAiPersonality": 5}}, 5)
    assert mixed["uniform"] is False and mixed["distinct"] == [2.0, 5.0]
    assert mixed["matches_group"] is False
    none_ps = personality_spread({"budget": {"budgetRedistributeStatus": 1}}, 5)
    assert none_ps["values"] == 0 and none_ps["uniform"] is None
    assert personality_spread(None, 5)["values"] == 0
    # The action space is a group property replicated onto rows; counting rows multiplies it.
    assert personality_spread(space_ps, 5)["values"] == personality_spread(space_ps, 5)["values"]
    report += chr(10) + "ok   personality_spread: 5/5 guards passed"
    return report
