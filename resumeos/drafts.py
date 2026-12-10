"""Evidence-grounded Markdown drafts for local review."""

import re
from pathlib import Path
from string import Template

from .model import CONTEXTS, require
from .ranking import evidence_by_skill, normalize

ROOT = Path(__file__).resolve().parents[1]
CONFIRMED = {"E1", "E2", "E3"}


def md(text):
    return re.sub(r"([\\\x60*_[\]<>#!&|~])", r"\\\1", text.strip())


def section(title, content):
    return f"## {title}\n\n{content}" if content else ""


def bullets(lines):
    return "\n".join(f"- {line}" for line in lines)


def statement(entry):
    return md(entry["statement"])


def experiences(person):
    return {entry["id"].strip(): entry for entry in person.get("experience", [])}


def title(entry):
    return " · ".join(md(entry[key]) for key in ("title", "organization", "period")
                      if entry.get(key, "").strip())


def selected_evidence(evidence, role):
    required = {normalize(skill) for skill in role.get("required_skills", [])}
    preferred = {normalize(skill) for skill in role.get("preferred_skills", [])}

    def sort_key(entry):
        skills = {normalize(skill) for skill in entry.get("skills", [])}
        return (-len(skills & required), -len(skills & preferred), entry["level"], entry["id"])

    return sorted((entry for entry in evidence if entry["level"] in CONFIRMED), key=sort_key)


def context_label(entry, entries):
    experience = entries[entry["experience_id"].strip()]
    return CONTEXTS[experience["context"]]


def cv(person, evidence, role, template):
    require(person.get("name", "").strip(), "Enter a name in the profile to draft a CV.")
    entries = experiences(person)
    ordered = selected_evidence(evidence, role)
    by_experience = {}
    for item in ordered:
        by_experience.setdefault(item["experience_id"].strip(), []).append(item)

    def history(contexts):
        blocks = []
        for ref, entry in entries.items():
            if entry["context"] in contexts:
                block = f"### {title(entry)}\n\n{CONTEXTS[entry['context']]}"
                highlights = by_experience.get(ref, [])[:3]
                if highlights:
                    block += "\n\n" + bullets(map(statement, highlights))
                blocks.append(block)
        return "\n\n".join(blocks)

    identity = "# " + md(person["name"])
    headline = person.get("headline", "")
    contact = " · ".join(md(value) for value in person.get("contact", []))
    for value in (md(headline), contact):
        if value:
            identity += "\n\n" + value

    skills = {}
    for entry in ordered:
        for skill in entry.get("skills", []):
            skills.setdefault(normalize(skill), md(skill))
    sections = {
        "identity": identity,
        "summary": section("Profile", md(person.get("summary", ""))),
        "target": section("Career target", md(person.get("target", ""))),
        "employment": section("Employment history", history({"employment"})),
        "other": section("Projects and other experience", history(set(CONTEXTS) - {"employment"})),
        "projects": section("Projects and independent work", history({"project", "independent"})),
        "community": section("Education and volunteer experience", history({"education", "volunteer"})),
        "education": section("Education", bullets(map(md, person.get("education", [])))),
        "skills": section("Skills", ", ".join(skills.values())),
        "selected": section("Selected evidence", bullets(
            f"**{context_label(entry, entries)}** · {statement(entry)}" for entry in ordered[:3])),
    }
    layout = Template((ROOT / "templates" / "cv" / f"{template}.md").read_text(encoding="utf-8"))
    return re.sub(r"\n{3,}", "\n\n", layout.substitute(sections)).strip() + "\n"


def relevant_evidence(evidence, role):
    listed = {normalize(skill) for key in ("required_skills", "preferred_skills")
              for skill in role.get(key, [])}
    return [entry for entry in selected_evidence(evidence, role)
            if listed.intersection(normalize(skill) for skill in entry.get("skills", []))]


def letter(person, evidence, role):
    require(person.get("name", "").strip(), "Enter a name in the profile to draft a letter.")
    entries = experiences(person)
    relevant = relevant_evidence(evidence, role)[:2]
    require(relevant, "Add at least one E1–E3 evidence item for a listed role skill to draft a letter.")
    proof = "\n\n".join(f"**{context_label(entry, entries)}** · {statement(entry)}" for entry in relevant)
    return (
        f"Dear hiring team,\n\nI am applying for the {md(role['title'])} position "
        f"at {md(role['employer'])}. The following experience is relevant to the role.\n\n"
        f"{proof}\n\nI would welcome the opportunity to discuss how this experience could "
        f"support your team. Thank you for considering my application.\n\n"
        f"Kind regards,\n\n{md(person['name'])}\n"
    )


def interview(person, evidence, role):
    entries = experiences(person)
    matches = evidence_by_skill(selected_evidence(evidence, role))
    parts = [f"# Interview preparation\n\n{md(role['title'])} · {md(role['employer'])}"]
    for field, heading in (("required_skills", "Required skills"), ("preferred_skills", "Preferred skills")):
        topics = []
        for skill in role.get(field, []):
            items = matches.get(normalize(skill), [])
            topic = f"### {md(skill)}\n\nDescribe a time you used {md(skill)}. What did you own?"
            if items:
                item = items[0]
                story = bullets(f"**{key.title()}** · {md(item.get(key, '')) or 'Prepare a verified detail.'}"
                                for key in ("situation", "task", "action", "result"))
                topic += (f"\n\n**Evidence** · {md(item['id'])} · {context_label(item, entries)}"
                          f"\n\n{statement(item)}\n\n{story}")
            else:
                topic += "\n\n**Evidence gap** · Prepare a verified example or explain the gap honestly."
            topics.append(topic)
        if topics:
            parts.append(section(heading, "\n\n".join(topics)))
    parts.append(section("Questions for the interviewer", bullets((
        "What outcomes matter most in the first few months?",
        "Who are the key partners, and how are decisions made?",
        "How will progress in this role be assessed?",
    ))))
    return "\n\n".join(parts) + "\n"


def audit(kind, actual, person, evidence, role, template):
    expected = cv(person, evidence, role, template) if kind == "cv" else letter(person, evidence, role)
    matches = evidence_by_skill(selected_evidence(evidence, role))
    gaps = [skill for skill in role.get("required_skills", []) if normalize(skill) not in matches]
    same = actual.replace("\r\n", "\n") == expected
    return {
        "status": "draft_matches" if same else "review_required",
        "matches_current_inputs": same,
        "required_skills_to_review": gaps,
        "manual_checks": [
            "Confirm dates, employers, credentials, ownership and any figures against records.",
            "Confirm that contact details are intended for this recipient.",
            "Review relevance, clarity and formatting after exporting the document.",
        ],
    }
