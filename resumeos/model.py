"""Input contracts for structured local data."""

import json
import re
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit


TEMPLATES = ("chronological", "career-change", "early-career",
             "technical", "leadership", "portfolio")
CONTEXTS = {
    "employment": "Employment", "project": "Project",
    "education": "Education", "volunteer": "Volunteer work",
    "independent": "Independent work",
}
DIMENSIONS = ("scope", "growth", "interest")


class InputError(ValueError):
    """The input needs correction."""


def require(condition, message):
    if not condition:
        raise InputError(message)


def read_json(path):
    def checked_object(pairs):
        result = dict(pairs)
        require(len(result) == len(pairs), "JSON contains a duplicate field.")
        return result

    def reject_constant(_):
        raise InputError("JSON numbers must be finite.")

    with Path(path).open(encoding="utf-8-sig") as file:
        return json.load(file, object_pairs_hook=checked_object, parse_constant=reject_constant)


def fields(value, allowed, label):
    require(isinstance(value, dict), f"{label} must be an object.")
    require(not value.keys() - set(allowed.split()), f"{label} has an unknown field.")


def array(value, label):
    require(isinstance(value, list), f"{label} must be an array.")
    return value


def line(value, label, optional=False):
    require(isinstance(value, str), f"{label} must be text.")
    require(not any(ord(char) < 32 or ord(char) == 127 for char in value),
            f"{label} must be on one line.")
    require(optional or bool(value.strip()), f"{label} is required.")
    return value.strip()


def terms(values, label):
    return [line(item, label) for item in array(values, label)]


def bounded(value, low, high, label):
    require(type(value) in (int, float) and low <= value <= high,
            f"{label} must be a number from {low} to {high}.")
    return value


def iso_date(value, label):
    value = line(value, label)
    require(bool(re.fullmatch(r"\d{4}-\d{2}-\d{2}", value)), f"{label} must use YYYY-MM-DD.")
    try:
        return date.fromisoformat(value)
    except ValueError as exc:
        raise InputError(f"{label} must be a valid calendar date.") from exc


def public_url(value, label):
    value = line(value, label)
    require(not re.search(r"\s", value), f"{label} has an invalid URL.")
    try:
        url = urlsplit(value)
        port = url.port
    except ValueError as exc:
        raise InputError(f"{label} has an invalid URL.") from exc
    require(url.scheme == "https" and url.hostname and not url.username
            and not url.password and port in (None, 443),
            f"{label} must be an HTTPS URL without embedded credentials.")
    return value


def money(item, label, salary=False):
    fields(item, "min max currency period" if salary else "amount currency period", label)
    require(bool(re.fullmatch(r"[A-Z]{3}", line(item.get("currency"), f"{label}.currency"))),
            f"{label}.currency must be a three-letter uppercase code.")
    require(item.get("period") in ("hour", "month", "year"),
            f"{label}.period must be hour, month or year.")
    for name in ("min", "max") if salary else ("amount",):
        bounded(item.get(name), 0, 10**12, f"{label}.{name}")
    if salary:
        require(item["min"] <= item["max"], f"{label}.min must be no greater than max.")
    return item


def job(item):
    fields(item, "id title employer location arrangement employment salary required_skills "
           "preferred_skills opportunity url requisition_id posting deadline", "Job")
    for key in ("id", "title", "employer"):
        line(item.get(key), f"Job.{key}")
    for key in ("location", "arrangement", "employment", "requisition_id"):
        if item.get(key) is not None:
            line(item[key], f"Job.{key}")
    for key in ("required_skills", "preferred_skills"):
        skills = terms(item.get(key, []), f"Job.{key}")
        require(len({s.casefold() for s in skills}) == len(skills),
                f"Job.{key} contains duplicate skills.")
    if item.get("salary") is not None:
        money(item["salary"], "Job.salary", salary=True)
    if item.get("url") is not None:
        public_url(item["url"], "Job.url")
    if item.get("deadline") is not None:
        iso_date(item["deadline"], "Job.deadline")
    ratings = item.get("opportunity", {})
    fields(ratings, " ".join(DIMENSIONS), "Job.opportunity")
    for key, rating in ratings.items():
        bounded(rating, 0, 100, f"Job.opportunity.{key}")
    if item.get("posting") is not None:
        posting = item["posting"]
        fields(posting, "status checked_on source_url first_check application", "Job.posting")
        if "first_check" in posting:
            iso_date(posting["first_check"], "Job.posting.first_check")
        if "application" in posting:
            route = posting["application"]
            fields(route, "kind url matching", "Application")
            require(route.get("kind") in ("form", "alternative", "blocked"), "Invalid route.")
            require(type(route.get("matching")) is bool, "Expected matching flag.")
            if route["kind"] == "form" or "url" in route:
                public_url(route.get("url"), "Application.url")
        require(posting.get("status") in ("open", "closed", "unknown"), "Invalid posting status.")
        iso_date(posting.get("checked_on"), "Job.posting.checked_on")
        public_url(posting.get("source_url"), "Job.posting.source_url")
    return item


def profile(item):
    fields(item, "name contact headline summary target experience education", "Profile")
    for key in ("name", "headline", "summary", "target"):
        line(item.get(key, ""), f"Profile.{key}", optional=True)
    terms(item.get("contact", []), "Profile.contact")
    terms(item.get("education", []), "Profile.education")
    ids = set()
    for entry in array(item.get("experience", []), "Profile.experience"):
        fields(entry, "id title organization period context", "Experience")
        ref = line(entry.get("id"), "Experience.id")
        require(ref not in ids, "Experience IDs must be unique.")
        ids.add(ref)
        line(entry.get("title"), "Experience.title")
        for key in ("organization", "period"):
            line(entry.get(key, ""), f"Experience.{key}", optional=True)
        require(entry.get("context") in CONTEXTS, "Invalid experience context.")
    return item


def bank(items, person):
    experiences = {entry["id"].strip(): entry for entry in person.get("experience", [])}
    ids = set()
    for item in array(items, "Evidence"):
        fields(item, "id experience_id statement skills level situation task action result", "Evidence")
        ref = line(item.get("id"), "Evidence.id")
        require(ref not in ids, "Evidence IDs must be unique.")
        ids.add(ref)
        experience = line(item.get("experience_id"), "Evidence.experience_id")
        require(experience in experiences, "Evidence references an unknown experience ID.")
        line(item.get("statement"), "Evidence.statement")
        terms(item.get("skills", []), "Evidence.skills")
        require(item.get("level") in ("E1", "E2", "E3", "E4", "E5"), "Invalid evidence level.")
        for key in ("situation", "task", "action", "result"):
            line(item.get(key, ""), f"Evidence.{key}", optional=True)
    return items


def preferences(item):
    fields(item, "allowed_employment allowed_arrangements allowed_locations minimum_salary "
           "target_salary fit_weight required_weight opportunity_weights", "Preferences")
    for key in ("allowed_employment", "allowed_arrangements", "allowed_locations"):
        terms(item.get(key, []), f"Preferences.{key}")
    for key in ("minimum_salary", "target_salary"):
        if item.get(key) is not None:
            money(item[key], f"Preferences.{key}")
    minimum, target = item.get("minimum_salary"), item.get("target_salary")
    if minimum and target:
        require((minimum["currency"], minimum["period"]) == (target["currency"], target["period"])
                and minimum["amount"] <= target["amount"],
                "Target and minimum salaries must use the same basis and target must meet minimum.")
    bounded(item.get("fit_weight", 0.65), 0, 1, "Preferences.fit_weight")
    bounded(item.get("required_weight", 0.8), 0, 1, "Preferences.required_weight")
    weights = item.get("opportunity_weights", {})
    fields(weights, "scope growth interest compensation", "Preferences.opportunity_weights")
    for key, weight in weights.items():
        bounded(weight, 0, 100, f"Preferences.opportunity_weights.{key}")
    return item
