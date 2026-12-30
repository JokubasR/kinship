import re
import unittest

from lineage.gedcom import export


class GedcomTest(unittest.TestCase):
    def setUp(self):
        self.case = {
            "people": {p: {"living": "deceased", "label": "PRIVATE"} for p in ("P1", "P2", "P3")},
            "sources": {
                "S1": {"citation": "Example register", "locator": "Leaf 12", "accessed": "2025-01-05",
                       "url": "https://example.test/leaf", "notes": "PRIVATE"},
                "S2": {"citation": "PRIVATE", "locator": "PRIVATE", "accessed": "2025-01-06"},
            },
            "claims": {},
        }
        for i, name in enumerate(("Žara Example", "Fictional Mother", "Fictional Father"), 1):
            self.claim(f"P{i}", "name", value=name)

    def claim(self, person, kind, **fields):
        claims = self.case["claims"]
        cid = f"C{len(claims) + 1}"
        claims[cid] = {"person": person, "type": kind, "evidence": [
            {"source": "S1", "bearing": "supports", "quote": "PRIVATE"},
            {"source": "S2", "bearing": "challenges"},
            {"source": "S2", "bearing": "context"},
        ], **fields}
        return cid

    def render(self, *excluded):
        return export(self.case, set(self.case["claims"]).difference(excluded))

    def test_links_and_supporting_citations(self):
        self.claim("P1", "parent", target="P2", role="birth mother")
        self.claim("P1", "parent", target="P3", role="birth father")
        self.claim("P2", "partner", target="P3")
        text, warnings = self.render()
        self.assertTrue(text.startswith("0 HEAD\n"))
        self.assertIn("2 VERS 5.5.1\n2 FORM LINEAGE-LINKED\n1 CHAR UTF-8\n", text)
        self.assertTrue(text.endswith("0 TRLR\n"))
        self.assertIn("1 NAME Žara Example\n2 SOUR @S1@\n3 PAGE Leaf 12", text)
        self.assertIn("1 FAMC @F1@\n2 PEDI birth", text)
        self.assertEqual(text.count("1 FAMS @F1@"), 2)
        self.assertIn("0 @F1@ FAM\n1 HUSB @I3@\n1 WIFE @I2@\n1 CHIL @I1@\n1 SOUR @S1@", text)
        self.assertNotRegex(text, r"PRIVATE| MARR| SEX | NOTE ")
        self.assertEqual(text.count("0 @S1@ SOUR"), 1)
        self.assertIn("Example register https://example.test/leaf (accessed 2025-01-05)", text)
        self.assertTrue(any("partner" in w for w in warnings))
        self.assertTrue(any("Confidential" in w for w in warnings))
        refs = set(re.findall(r"^0 (@\w+@)", text, re.M))
        self.assertEqual(set(re.findall(r"^\d+ \w+ (@\w+@)$", text, re.M)), refs)

    def test_eligible_people_and_current_acceptance_only(self):
        self.case["people"]["P2"]["living"] = "living"
        self.case["people"]["P3"]["living"] = "unknown"
        self.claim("P1", "parent", target="P2", role="birth mother")
        self.claim("P1", "parent", target="P3", role="birth father")
        excluded = self.claim("P1", "name", value="Old secret")
        text, warnings = self.render(excluded)
        self.assertEqual(text.count(" INDI\n"), 1)
        self.assertNotRegex(text, r"Old secret|Fictional|FAM")
        self.assertTrue(any("ineligible" in w for w in warnings))
        empty, _ = export(self.case, set())
        self.assertNotRegex(empty, r" INDI|Register|@S|Žara")

    def test_ambiguous_and_other_parent_types_are_never_guessed(self):
        for parent in ("P2", "P3"):
            self.claim("P1", "parent", target=parent, role="birth mother")
        self.claim("P1", "parent", target="P3", role="adoptive")
        text, warnings = self.render()
        self.assertNotIn("FAM", text)
        self.assertTrue(any("ambiguous" in w for w in warnings))

    def test_precision_dates_places_and_privacy(self):
        self.claim("P1", "birth", date="1860-02-04", place="Šilas", value="PRIVATE")
        self.claim("P1", "death", date="1920-12")
        self.claim("P2", "birth", date="1830")
        self.claim("P3", "birth", date="before harvest")
        self.claim("P3", "death", date="X" * 50)
        text, warnings = self.render()
        self.assertIn("1 BIRT\n2 DATE 4 FEB 1860\n2 PLAC Šilas\n2 SOUR", text)
        self.assertIn("1 DEAT\n2 DATE DEC 1920", text)
        self.assertIn("2 DATE 1830\n", text)
        self.assertIn("2 DATE (before harvest)", text)
        self.assertIn("1 DEAT Y\n", text)
        self.assertTrue(any("overlong DATE" in w for w in warnings))
        self.assertNotIn("PRIVATE", text)

    def test_utf8_long_lines_escape_and_tag_injection(self):
        source = self.case["sources"]["S1"]
        source["citation"] = "Š" * 121 + "z@z" + "\r\n0 TRLR\n" + "a" * 300
        source["locator"] = "b" * 300
        text, _ = self.render()
        self.assertTrue(all(len(line.encode()) <= 253 for line in text.splitlines()))
        self.assertEqual(text.splitlines().count("0 TRLR"), 1)
        restored = text.replace("\n2 CONC ", "")
        self.assertIn("Š" * 121 + "z@@z 0 TRLR " + "a" * 300 + ", " + "b" * 300, restored)
