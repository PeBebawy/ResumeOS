"""Validate the public release boundary without real private data."""

import io
import unittest
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from resumeos import privacy

ROOT = Path(__file__).resolve().parents[1]


class ReleasePrivacy(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.entries = privacy.source_entries(ROOT)

    def test_release_round_trip_is_reproducible(self):
        data = privacy.zip_bytes(self.entries)
        self.assertEqual(privacy.verify(data), len(privacy.RELEASE_FILES))
        self.assertEqual(data, privacy.zip_bytes(dict(reversed(list(self.entries.items())))))

    def test_rejects_unexpected_members_and_zip_comments(self):
        for extra in (".git/config", "../outside.txt", "private/profile.json"):
            with self.subTest(extra=extra), self.assertRaises(privacy.PrivacyError):
                privacy.verify(privacy.zip_bytes({**self.entries, extra: b"synthetic"}))
        with self.assertRaises(privacy.PrivacyError):
            privacy.verify(privacy.zip_bytes(self.entries) + b"hidden metadata")

    def test_rejects_identifier_formats_without_echoing_match(self):
        cases = {
            "email": "fixture" + "@" + "unapproved" + "." + "demo",
            "web URL": "https" + "://" + "unapproved" + "." + "demo/path",
            "user path": "C:" + "\\Users\\" + "FictionalLocal\\Documents",
            "phone": "+" + "999 123 456 789",
            "credential": "gh" + "p_" + "X" * 25,
        }
        for kind, token in cases.items():
            with self.subTest(kind=kind), self.assertRaises(privacy.PrivacyError) as error:
                privacy.scan_text(token.encode(), "test fixture")
            self.assertNotIn(token, str(error.exception))

    def test_optional_private_denylist(self):
        entries = {**self.entries, "CHANGELOG.md": b"Fictitious review marker"}
        package = privacy.zip_bytes(entries)
        with self.assertRaisesRegex(privacy.PrivacyError, "denylist"):
            privacy.verify(package, ["FICTITIOUS REVIEW MARKER"])

    def test_tracker_is_blank_and_has_no_profile_metadata(self):
        with zipfile.ZipFile(io.BytesIO(self.entries[privacy.TRACKER])) as workbook:
            self.assertEqual(set(workbook.namelist()), privacy.TRACKER_MEMBERS)
            applications = ElementTree.fromstring(workbook.read("xl/worksheets/sheet1.xml"))
            rows = applications.findall(".//{*}row")
            for row in rows:
                if int(row.get("r")) >= 7:
                    populated = [cell for cell in row
                                 if any(cell.find(f"{{*}}{tag}") is not None
                                        for tag in ("v", "is", "f"))]
                    self.assertFalse(populated)
            self.assertIsNotNone(applications.find(".//{*}pane"))
            self.assertEqual(len(applications.findall(".//{*}dataValidation")), 2)
            overview = ElementTree.fromstring(workbook.read("xl/worksheets/sheet2.xml"))
            totals = overview.findall(".//{*}f")
            self.assertEqual(len(totals), 10)

    def test_rejects_modified_or_enriched_tracker(self):
        with self.assertRaisesRegex(privacy.PrivacyError, "reviewed blank template"):
            privacy.scan_tracker(self.entries[privacy.TRACKER] + b"extra bytes", ())
        output = io.BytesIO()
        with zipfile.ZipFile(io.BytesIO(self.entries[privacy.TRACKER])) as source:
            with zipfile.ZipFile(output, "w") as archive:
                for name in source.namelist():
                    archive.writestr(name, source.read(name))
                archive.writestr("docProps/core.xml", "<creator>Fixture Author</creator>")
        with self.assertRaisesRegex(privacy.PrivacyError, "unexpected"):
            privacy.scan_tracker(output.getvalue(), ())


if __name__ == "__main__":
    unittest.main()
