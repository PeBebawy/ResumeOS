"""Build and verify an allowlisted, metadata-neutral public release ZIP."""

import argparse
import hashlib
import io
import re
import stat
import sys
import unicodedata
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from . import __version__

TRACKER = "tracker/Application Tracker.xlsx"
TRACKER_SHA256 = "05c79d099918ee08063880b68e8f2158e2f1699508b3fa0c8078e426e8c42217"
TRACKER_MEMBERS = {
    "[Content_Types].xml", "_rels/.rels",
    "xl/workbook.xml", "xl/_rels/workbook.xml.rels", "xl/styles.xml",
    "xl/theme/theme1.xml", "xl/sharedStrings.xml",
    "xl/worksheets/sheet1.xml", "xl/worksheets/sheet2.xml",
    "xl/worksheets/_rels/sheet1.xml.rels", "xl/tables/table1.xml",
}
RELEASE_FILES = {
    "resumeos/decision.py", "examples/assessment.synthetic.json", "tests/test_decision.py",
    ".gitignore", "CHANGELOG.md", "LICENSE", "README.md", "VERSION", "ResumeOS_AI_Assistant.md", "tests/test_assistant.py",
    "automations/company-watch.md", "automations/search-watch.md",
    "config/preferences.example.json",
    "docs/input-reference.md", "docs/onboarding.md", "docs/project-instructions.md",
    "docs/privacy.md",
    "examples/achievements.synthetic.json", "examples/job.synthetic.json",
    "examples/jobs.synthetic.json", "examples/profile.synthetic.json",
    "resumeos/__init__.py", "resumeos/__main__.py", "resumeos/drafts.py",
    "resumeos/model.py", "resumeos/privacy.py", "resumeos/ranking.py",
    "templates/achievement-bank.json", "templates/jobs.json", "templates/master-profile.json",
    "templates/cv/career-change.md", "templates/cv/chronological.md",
    "templates/cv/early-career.md", "templates/cv/leadership.md",
    "templates/cv/portfolio.md", "templates/cv/technical.md",
    "tests/test_workflows.py", "tests/test_privacy.py", TRACKER,
}
ROOT = f"ResumeOS-v{__version__}"
MEMBER_LIMIT = 2_000_000
ARCHIVE_LIMIT = 10_000_000
SUSPECTS = {
    "email address": re.compile(r"[\w.+-]+@([\w.-]+\.[a-z]{2,})", re.I),
    "web URL": re.compile(r"https?://([a-z0-9][a-z0-9.-]*\.[a-z]{2,})", re.I),
    "local user path": re.compile(r"(?:[a-z]:[\\/]+Users[\\/]|/(?:home|Users)/)\S+", re.I),
    "international phone": re.compile(r"(?<![\w+])\+\d(?:[\s().-]*\d){7,14}(?!\d)"),
    "workspace reference": re.compile(r"(?:libfile_|file_)[a-f0-9]{24,}|/workspace[/]scratch/", re.I),
    "social profile": re.compile(r"(?:linkedin[.]com/in/|github[.]com/)[a-z0-9_-]+", re.I),
    "credential": re.compile(r"(?:-----BEGIN [A-Z ]*PRIVATE KEY-----|"
                             r"gh[pousr]_[A-Za-z0-9]{24,}|sk-[A-Za-z0-9_-]{20,}|"
                             r"AKIA[A-Z0-9]{16})"),
}
SCHEMA_HOSTS = {
    "schemas.openxmlformats.org", "www.w3.org", "schemas.microsoft.com", "purl.oclc.org",
}


class PrivacyError(ValueError):
    """The release did not pass its privacy contract."""


def synthetic_host(host):
    host = host.casefold()
    return host.endswith((".invalid", ".example", ".test")) or host in {
        "example.com", "example.net", "example.org",
    }


def scan_text(data, label, denylist=(), xml=False):
    try:
        text = unicodedata.normalize("NFKC", data.decode("utf-8-sig"))
    except UnicodeError as error:
        raise PrivacyError(f"{label}: expected UTF-8 text.") from error
    if "\x00" in text:
        raise PrivacyError(f"{label}: unexpected binary content.")
    for kind, pattern in SUSPECTS.items():
        for match in pattern.finditer(text):
            if kind in ("email address", "web URL"):
                host = match[1].casefold()
                if synthetic_host(host) or (xml and kind == "web URL" and host in SCHEMA_HOSTS):
                    continue
            raise PrivacyError(f"{label}: possible {kind}.")
    from urllib.parse import unquote
    folded = unicodedata.normalize("NFKC", unquote(text)).casefold()
    folded = "".join(c for c in folded if unicodedata.category(c) != "Cf")
    for term in denylist:
        if unicodedata.normalize("NFKC", term).casefold() in folded:
            raise PrivacyError(f"{label}: a local denylist term matched.")


def regular_archive_members(archive, expected, label):
    members = archive.infolist()
    if len(members) != len(expected) or {item.filename for item in members} != expected:
        raise PrivacyError(f"{label}: unexpected, duplicate or missing archive members.")
    for item in members:
        kind = stat.S_IFMT(item.external_attr >> 16)
        if (item.file_size > MEMBER_LIMIT or item.flag_bits & 1
                or item.is_dir() or kind not in (0, stat.S_IFREG)):
            raise PrivacyError(f"{label}: unsafe member type or size.")
    return {item.filename: archive.read(item) for item in members}


def scan_tracker(data, denylist):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        members = regular_archive_members(archive, TRACKER_MEMBERS, "Tracker workbook")
        if archive.comment:
            raise PrivacyError("Tracker workbook: unexpected archive comment.")
        for name, value in members.items():
            label = f"Tracker workbook / {name}"
            scan_text(value, label, denylist, xml=True)
            tree = ElementTree.fromstring(value)
            if any(node.get("TargetMode", "").casefold() == "external" for node in tree.iter()):
                raise PrivacyError("Tracker workbook: external relationship detected.")
    if hashlib.sha256(data).hexdigest() != TRACKER_SHA256:
        raise PrivacyError("Tracker workbook: bytes differ from the reviewed blank template.")


def scan_files(entries, denylist=()):
    if entries.keys() != RELEASE_FILES:
        raise PrivacyError("Release content differs from the allowlist.")
    for name in sorted(entries):
        if name == TRACKER:
            scan_tracker(entries[name], denylist)
        else:
            scan_text(entries[name], name, denylist)


def is_redirect(status):
    return stat.S_ISLNK(status.st_mode) or bool(
        getattr(status, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)
    )


def source_entries(root):
    if is_redirect(root.lstat()) or not root.is_dir():
        raise PrivacyError("Source must be a regular release directory.")
    entries = {}
    for name in sorted(RELEASE_FILES):
        relative = Path(name)
        for parent in relative.parents:
            if is_redirect((root / parent).lstat()):
                raise PrivacyError(f"{name}: linked parent directory.")
        path = root / relative
        status = path.lstat()
        if is_redirect(status) or not stat.S_ISREG(status.st_mode) or status.st_size > MEMBER_LIMIT:
            raise PrivacyError(f"{name}: expected a regular file within the size limit.")
        entries[name] = path.read_bytes()
    return entries


def zip_bytes(entries):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as archive:
        for name in sorted(entries):
            member = zipfile.ZipInfo(f"{ROOT}/{name}", date_time=(1980, 1, 1, 0, 0, 0))
            member.create_system = 3
            member.external_attr = (stat.S_IFREG | 0o644) << 16
            archive.writestr(member, entries[name])
    return buffer.getvalue()


def verify(data, denylist=()):
    if len(data) > ARCHIVE_LIMIT:
        raise PrivacyError("Release archive is too large.")
    paths = {f"{ROOT}/{name}" for name in RELEASE_FILES}
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        members = regular_archive_members(archive, paths, "Release ZIP")
    entries = {path.split("/", 1)[1]: value for path, value in members.items()}
    if data != zip_bytes(entries):
        raise PrivacyError("Release ZIP contains unexpected metadata or archive bytes.")
    scan_files(entries, denylist)
    return len(entries)


def scan_index(denylist=()):
    """Review staged bytes, even if a different working copy passes."""
    import subprocess

    def git(*args):
        return subprocess.run(["git", *args], check=True, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL).stdout

    try:
        index = git("ls-files", "--stage", "-z", "--full-name")
        entries = {}
        for record in index.split(b"\0"):
            if not record:
                continue
            info, raw_path = record.split(b"\t", 1)
            mode, oid, stage = info.split()
            path = raw_path.decode()
            if mode not in (b"100644", b"100755") or stage != b"0" or path not in RELEASE_FILES:
                raise PrivacyError("Unreviewed path, link or conflict in index.")
            if int(git("cat-file", "-s", oid.decode())) > MEMBER_LIMIT:
                raise PrivacyError("Staged file exceeds review limit.")
            entries[path] = git("cat-file", "blob", oid.decode())
        scan_files(entries, denylist)
        return len(entries)
    except (subprocess.CalledProcessError, UnicodeError) as error:
        raise PrivacyError("Unable to read Git index.") from error


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--denylist", type=Path, help="Local UTF-8 file with one private term per line.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("index", help="Scan the complete Git index before committing.")
    pack = commands.add_parser("pack", help="Build and verify a release ZIP from reviewed files.")
    pack.add_argument("source", type=Path)
    pack.add_argument("archive", type=Path)
    check = commands.add_parser("verify", help="Scan the exact release ZIP.")
    check.add_argument("archive", type=Path)
    args = parser.parse_args()
    try:
        denylist = ()
        if args.denylist:
            denylist = tuple(term.strip() for term in args.denylist.read_text(
                encoding="utf-8-sig").splitlines() if term.strip())
        if args.command == "index":
            print(f"PASS: checked {scan_index(denylist)} staged files.")
            return 0
        if args.command == "pack":
            data = zip_bytes(source_entries(args.source))
            count = verify(data, denylist)
            with args.archive.open("xb") as file:
                file.write(data)
        else:
            if args.archive.stat().st_size > ARCHIVE_LIMIT:
                raise PrivacyError("Release archive is too large.")
            data = args.archive.read_bytes()
            count = verify(data, denylist)
        print(f"PASS: checked {count} release files and the nested tracker workbook.")
        print(f"SHA-256 {hashlib.sha256(data).hexdigest()}")
    except (OSError, ValueError, zipfile.BadZipFile, RuntimeError, ElementTree.ParseError) as error:
        if isinstance(error, PrivacyError):
            print(f"Privacy check failed: {error}", file=sys.stderr)
        else:
            print("Privacy check failed: unreadable source, archive or workbook.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
