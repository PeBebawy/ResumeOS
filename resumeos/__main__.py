"""Run ResumeOS from the extracted repository."""

import argparse
import json
import shutil
import sys
from datetime import date
from pathlib import Path

from . import __version__, drafts, model, ranking


def parser():
    cli = argparse.ArgumentParser(prog="python -m resumeos", description=__doc__)
    cli.add_argument("--version", action="version", version=f"ResumeOS {__version__}")
    commands = cli.add_subparsers(dest="command", required=True)
    init = commands.add_parser("init", help="Create a new private workspace with blank inputs.")
    init.add_argument("directory", nargs="?", type=Path, default=Path("private"))

    review = commands.add_parser("decide", help="Evaluate a V25 assessment and its gates.")
    review.add_argument("assessment")
    helpers = {
        "rank": "Score job records and explain their rank.",
        "watch": "Report fresh, individually confirmed postings from collected records.",
        "cv": "Draft a Markdown CV from evidence.",
        "letter": "Draft a Markdown cover letter.",
        "interview": "Prepare questions and evidence for an interview.",
        "qa": "Compare a draft with the specified source inputs.",
    }
    for name, help_text in helpers.items():
        cmd = commands.add_parser(name, help=help_text)
        cmd.add_argument("--profile", default="private/profile.json")
        cmd.add_argument("--evidence", default="private/achievements.json")
        cmd.add_argument("--out", type=Path, help="Write to a new file, or omit to print.")
        if name in ("rank", "watch"):
            cmd.add_argument("--jobs", required=True)
            cmd.add_argument("--preferences", default="private/preferences.json")
            cmd.add_argument("--as-of", help="Evaluation date, YYYY-MM-DD. Defaults to today.")
        else:
            cmd.add_argument("--job", required=True)
        if name in ("cv", "qa"):
            cmd.add_argument("--template", choices=model.TEMPLATES, default="chronological")
        if name == "watch":
            cmd.add_argument("--max-age", type=int, default=2)
            cmd.add_argument("--strict", action="store_true", help="Require a second check and an application route.")
            cmd.add_argument("--history", help="Prior jobs as a JSON array, matched by ID, URL or employer and requisition.")
            cmd.add_argument("--seen", help="Optional JSON array of already tracked job IDs.")
        if name == "qa":
            cmd.add_argument("--kind", choices=("cv", "letter"), required=True)
            cmd.add_argument("--document", type=Path, required=True)
    return cli


def init_workspace(directory):
    sources = {
        "profile.json": "templates/master-profile.json",
        "achievements.json": "templates/achievement-bank.json",
        "preferences.json": "config/preferences.example.json",
        "jobs.json": "templates/jobs.json",
        "seen.json": "templates/jobs.json",
        "Application Tracker.xlsx": "tracker/Application Tracker.xlsx",
    }
    directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    for name, source in sources.items():
        shutil.copyfile(drafts.ROOT / source, directory / name)


def run(args):
    if args.command == "init":
        init_workspace(args.directory)
        return "Created a workspace with blank inputs and an application tracker.\n", 0
    if args.command == "decide":
        from .decision import decide
        return json.dumps(decide(model.read_json(args.assessment)), indent=2) + "\n", 0
    person = model.profile(model.read_json(args.profile))
    evidence = model.bank(model.read_json(args.evidence), person)
    if args.command in ("rank", "watch"):
        roles = [model.job(item) for item in model.array(model.read_json(args.jobs), "Jobs")]
        prefs = model.preferences(model.read_json(args.preferences))
        as_of = model.iso_date(args.as_of, "As-of date") if args.as_of else date.today()
        if args.command == "watch":
            seen = model.terms(model.read_json(args.seen), "Seen IDs") if args.seen else []
            history = model.array(model.read_json(args.history), "History") if args.history else []
            result = ranking.watch(roles, prefs, evidence, as_of, args.max_age, seen,
                                   strict=args.strict, history=history)
        else:
            result = ranking.rank(roles, prefs, evidence, as_of)
        return json.dumps(result, indent=2, ensure_ascii=False) + "\n", 0

    role = model.job(model.read_json(args.job))
    if args.command == "cv":
        return drafts.cv(person, evidence, role, args.template), 0
    if args.command == "letter":
        return drafts.letter(person, evidence, role), 0
    if args.command == "interview":
        return drafts.interview(person, evidence, role), 0
    content = args.document.read_text(encoding="utf-8-sig")
    report = drafts.audit(args.kind, content, person, evidence, role, args.template)
    return json.dumps(report, indent=2, ensure_ascii=False) + "\n", int(not report["matches_current_inputs"])


def main():
    args = parser().parse_args()
    try:
        output, status = run(args)
        if getattr(args, "out", None):
            import os
            fd = os.open(args.out, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as file:
                file.write(output)
        else:
            sys.stdout.write(output)
        return status
    except (OSError, ValueError) as error:
        print(f"ResumeOS: {error}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
