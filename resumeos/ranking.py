"""Transparent role ranking and a fail-closed job watch report."""

from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from .model import DIMENSIONS, iso_date, require

LEVEL_SCORE = {"E1": 100, "E2": 85, "E3": 60, "E4": 30, "E5": 0}
GATE_ORDER = {"PASS": 0, "CONDITIONAL": 1, "FAIL": 2}


def normalize(text):
    return text.strip().casefold()


def weighted(parts):
    known = [(value, weight) for value, weight in parts if value is not None and weight > 0]
    total = sum(weight for _, weight in known)
    return sum(value * weight for value, weight in known) / total if total else None


def evidence_by_skill(evidence):
    matches = {}
    for entry in evidence:
        if entry["level"] == "E5":
            continue
        for skill in entry.get("skills", []):
            matches.setdefault(normalize(skill), []).append(entry)
    return matches


def eligibility(role, prefs, requirements, as_of):
    checks = []

    def check(field, state, detail):
        checks.append({"field": field, "state": state, "detail": detail})

    for field, preference in (("employment", "allowed_employment"),
                              ("arrangement", "allowed_arrangements"),
                              ("location", "allowed_locations")):
        allowed = {normalize(value) for value in prefs.get(preference, [])}
        if allowed:
            value = role.get(field)
            if value is None:
                check(field, "CONDITIONAL", "Posting does not specify this field.")
            elif normalize(value) in allowed:
                check(field, "PASS", "Matches a configured value.")
            else:
                check(field, "FAIL", "Outside the configured values.")

    minimum = prefs.get("minimum_salary")
    salary = role.get("salary")
    if minimum:
        comparable = salary and (salary["currency"], salary["period"]) == (
            minimum["currency"], minimum["period"])
        if not comparable:
            check("minimum_salary", "CONDITIONAL", "Comparable salary range is unavailable.")
        elif salary["max"] < minimum["amount"]:
            check("minimum_salary", "FAIL", "Listed maximum is below the minimum.")
        elif salary["min"] < minimum["amount"]:
            check("minimum_salary", "CONDITIONAL", "Listed range straddles the minimum.")
        else:
            check("minimum_salary", "PASS", "Listed range meets the minimum.")

    gaps = [item["skill"] for item in requirements
            if item["score"] < LEVEL_SCORE["E3"]]
    if gaps:
        check("required_skills", "CONDITIONAL", "Evidence to confirm: " + ", ".join(gaps))
    if role.get("deadline") and iso_date(role["deadline"], "Job.deadline") < as_of:
        check("deadline", "FAIL", "The stated application deadline has passed.")
    posting = role.get("posting") or {}
    if (posting.get("status") == "closed"
            and iso_date(posting["checked_on"], "Job.posting.checked_on") <= as_of):
        check("posting", "FAIL", "The last supplied observation marked the posting closed.")
    return max((item["state"] for item in checks), key=GATE_ORDER.get, default="PASS"), checks


def rank_role(role, prefs, evidence, as_of):
    matches = evidence_by_skill(evidence)

    def skill_rows(field):
        rows = []
        for skill in role.get(field, []):
            items = sorted(matches.get(normalize(skill), []),
                           key=lambda entry: (entry["level"], entry["id"]))
            rows.append({"skill": skill, "score": LEVEL_SCORE[items[0]["level"]] if items else 0,
                         "evidence_ids": [entry["id"].strip() for entry in items]})
        return rows

    required = skill_rows("required_skills")
    preferred = skill_rows("preferred_skills")
    required_weight = prefs.get("required_weight", 0.8)
    fit = weighted([(weighted([(row["score"], 1) for row in required]), required_weight),
                    (weighted([(row["score"], 1) for row in preferred]), 1 - required_weight)])

    factors = {name: role.get("opportunity", {}).get(name) for name in DIMENSIONS}
    factors["compensation"] = None
    target, salary = prefs.get("target_salary"), role.get("salary")
    if target and salary and (target["currency"], target["period"]) == (salary["currency"], salary["period"]):
        midpoint = (salary["min"] + salary["max"]) / 2
        factors["compensation"] = min(100, 100 * midpoint / target["amount"]) if target["amount"] else 100
    weights = dict.fromkeys(factors, 1)
    weights.update(prefs.get("opportunity_weights", {}))
    opportunity = weighted([(value, weights[name]) for name, value in factors.items()])
    fit_weight = prefs.get("fit_weight", 0.65)
    priority = weighted([(fit, fit_weight), (opportunity, 1 - fit_weight)])
    state, checks = eligibility(role, prefs, required, as_of)

    def display(value):
        return None if value is None else round(value, 2)

    return {
        "id": role["id"].strip(), "title": role["title"], "employer": role["employer"],
        "url": role.get("url"), "eligibility": state, "checks": checks,
        "candidate_fit": display(fit), "opportunity_value": display(opportunity),
        "application_priority": display(priority), "required": required, "preferred": preferred,
        "opportunity_inputs": {name: display(value) for name, value in factors.items()},
        "opportunity_weights": weights,
    }


def rank(roles, prefs, evidence, as_of):
    results = [rank_role(role, prefs, evidence, as_of) for role in roles]
    require(len({result["id"] for result in results}) == len(results), "Job IDs must be unique.")
    return sorted(results, key=lambda row: (
        GATE_ORDER[row["eligibility"]],
        row["application_priority"] is None,
        -(row["application_priority"] or 0),
        row["id"],
    ))


def canonical_url(value):
    url = urlsplit(value.strip())
    query = [(key, val) for key, val in parse_qsl(url.query, keep_blank_values=True)
             if not key.casefold().startswith("utm_") and key.casefold() not in ("gclid", "fbclid")]
    return urlunsplit(("https", url.hostname.casefold(), url.path or "/",
                       urlencode(sorted(query)), ""))


def posting_keys(role):
    keys = set()
    if role.get("url"):
        keys.add(("url", canonical_url(role["url"])))
    if role.get("requisition_id"):
        keys.add(("requisition", normalize(role["employer"]), normalize(role["requisition_id"])))
    return keys


def duplicate_groups(roles):
    groups = []
    for role in roles:
        keys = posting_keys(role)
        combined = [role]
        remaining = []
        for existing_keys, members in groups:
            if keys & existing_keys:
                keys.update(existing_keys)
                combined.extend(members)
            else:
                remaining.append((existing_keys, members))
        groups = [*remaining, (keys, combined)]
    return [members for _, members in groups]


def verification(role, as_of, max_age):
    posting, url = role.get("posting"), role.get("url")
    if role.get("deadline") and iso_date(role["deadline"], "Job.deadline") < as_of:
        return "Deadline passed."
    if not posting or not url or canonical_url(url) != canonical_url(posting["source_url"]):
        return "A matching direct posting observation is missing."
    checked = iso_date(posting["checked_on"], "Job.posting.checked_on")
    if not 0 <= (as_of - checked).days <= max_age:
        return "Observation is outside the freshness window."
    if posting["status"] != "open":
        return "The posting was not confirmed open."
    return None


def route_issue(role, as_of, max_age):
    obs = role["posting"]
    route = obs.get("application", {})
    if not obs.get("first_check"):
        return "Missing first check."
    first = iso_date(obs["first_check"], "First check")
    if not 0 <= (as_of-first).days <= max_age or first.isoformat() > obs["checked_on"]:
        return "Invalid first check date."
    if route.get("kind") not in ("form", "alternative") or not route.get("matching"):
        return "Application route unverified."
    return None


def watch(roles, prefs, evidence, as_of, max_age=2, seen=(), *, strict=False, history=()):
    require(0 <= max_age <= 365, "Watch max age must be 0 to 365 days.")
    seen_ids = set(seen)
    from .model import fields, line, public_url
    prior = set()
    for entry in history:
        fields(entry, "id employer requisition_id url", "History entry")
        if "id" in entry:
            seen_ids.add(line(entry["id"], "History.id").strip())
        if "url" in entry:
            public_url(entry["url"], "History.url")
        if "requisition_id" in entry:
            line(entry.get("employer"), "History.employer")
            line(entry["requisition_id"], "History.requisition_id")
        require("id" in entry or posting_keys(entry), "Missing history key.")
        prior.update(posting_keys(entry))
    ranked = rank(roles, prefs, evidence, as_of)
    scores = {row["id"]: row for row in ranked}
    included, held = set(), []
    for group in duplicate_groups(roles):
        def stamp(role):
            return (role.get("posting") or {}).get("checked_on", "")

        latest = max(stamp(role) for role in group)
        current = [role for role in group if stamp(role) == latest]
        # Same-day conflicting reports are held until reviewed.
        state = {verification(role, as_of, max_age) or
                 (route_issue(role, as_of, max_age) if strict else None) for role in current}
        role = min(current, key=lambda item: item["id"].strip())
        role_id = role["id"].strip()
        if any(item["id"].strip() in seen_ids or prior & posting_keys(item) for item in group):
            issue = "Already tracked."
        elif len(state) > 1:
            issue = "Conflicting observations need review."
        else:
            issue = next(iter(state))
        aliases = sorted(item["id"].strip() for item in group if item is not role)
        if issue:
            held.append({"id": role_id, "duplicate_ids": aliases, "reason": issue})
        else:
            if strict:
                scores[role_id]["application"] = role["posting"]["application"]
            included.add(role_id)
            scores[role_id]["duplicate_ids"] = aliases
            scores[role_id]["checked_on"] = role["posting"]["checked_on"]
    return {
        "as_of": as_of.isoformat(),
        "open_roles": [row for row in ranked if row["id"] in included],
        "held": sorted(held, key=lambda row: row["id"]),
    }
