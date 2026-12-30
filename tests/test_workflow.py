"""Exercise the same workflow as the CLI in an isolated case directory."""
import io
import json
import re
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import family
from lineage import atlas, ledger


class WorkflowTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name) / "private"
        self.path = self.folder / "case.json"
        self.run_command("init")
        self.case = ledger.read(family.ROOT / "examples/case.json")

    def run_command(self, command, **options):
        with redirect_stdout(io.StringIO()) as output:
            family.run(SimpleNamespace(command=command, **options), self.folder)
        return output.getvalue()

    def report(self, filename="index.html"):
        text = (self.folder / filename).read_text(encoding="utf-8")
        return json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', text, re.S)[1])

    def test_init_preserves_work_and_never_seeds_demo_records(self):
        self.assertEqual(self.report()["case"], ledger.empty())
        self.assertFalse(self.report()["demo"])
        self.assertEqual(self.report("map.html")["places"], [])
        self.assertFalse(self.report("map.html")["demo"])
        family.save(self.path, self.case)
        self.run_command("init")
        self.assertEqual(ledger.read(self.path), self.case)
        self.assertIn("Q1", self.run_command("next"))

    def test_map_refresh_and_snapshot_keep_case_and_locations_separate(self):
        family.save(self.path, self.case)
        self.assertIn("C12", self.run_command("map"))
        path = self.folder / "places.json"
        note = '</script><img src="https://example.test/">'
        config = {"places": {"Brindlewake Quay": dict(lat=55.4, lon=23.7, precision="region", note=note)}}
        family.save(path, config)
        self.run_command("init")
        self.assertEqual(ledger.read(path), config)
        result = self.report("map.html")
        self.assertNotIn("case", result)
        self.assertEqual(result["places"][0]["note"], note)
        self.assertNotIn(note, (self.folder / "map.html").read_text(encoding="utf-8"))
        self.assertEqual(len(result["places"][0]["events"]), 3)
        self.run_command("snapshot")
        snapshots = self.folder / "snapshots"
        backup, = snapshots.glob("case-*.json")
        self.assertEqual(ledger.read(backup), self.case)
        self.assertEqual(ledger.read(snapshots / backup.name.replace("case-", "places-")), config)
        config["places"]["Brindlewake Quay"]["candidate"] = True
        family.save(path, config)
        self.run_command("report")
        self.assertTrue(all(e["candidate"] for e in self.report("map.html")["places"][0]["events"]))
        self.assertEqual(ledger.read(self.path), self.case)

    def test_public_notebooks_match_only_the_fictional_inputs(self):
        folder = family.ROOT / "examples"
        states, _ = ledger.validate(self.case, folder)
        points = atlas.build(self.case, states, ledger.read(folder / "places.json"))
        self.assertFalse(points["unmapped"])
        self.assertTrue(all("(fictional)" in item["citation"] for item in self.case["sources"].values()))
        for filename, expected in (("index.html", family.render(self.case, states, demo=True)),
                                   ("map.html", family.render_map(points, demo=True))):
            with self.subTest(filename=filename):
                self.assertTrue((folder / filename).read_text(encoding="utf-8") == expected,
                                "Rebuild the public example using python3 family.py demo")

    def test_original_is_copied_once_and_verified_at_report_time(self):
        source = self.folder / "notes/scan.tif"
        source.write_bytes(b"fixture")
        ref = json.loads(self.run_command("preserve", source="S1", file=source))
        self.case["sources"]["S1"].update(ref)
        family.save(self.path, self.case)
        source.write_bytes(b"modified")
        with self.assertRaises(FileExistsError):
            self.run_command("preserve", source="S1", file=source)
        self.run_command("report")
        self.assertEqual(self.report()["states"]["C1"], "revisit")
        (self.folder / ref["file"]).write_bytes(b"corrupted")
        with self.assertRaisesRegex(ValueError, "original has changed"):
            self.run_command("report")

    def test_review_writes_a_snapshot_and_does_not_export_candidates(self):
        del self.case["claims"]["C1"]["reviews"]
        family.save(self.path, self.case)
        with self.assertRaises(ValueError):
            self.run_command("review", ids=["C1", "C5"], by="Fictional")
        self.assertEqual(ledger.read(self.path), self.case)
        self.run_command("review", ids=["C1"], by="Fictional")
        self.assertEqual(self.report()["states"]["C1"], "accepted")
        backup, = (self.folder / "snapshots").glob("case-*.json")
        self.assertEqual(ledger.read(backup), self.case)
        places, = (self.folder / "snapshots").glob("places-*.json")
        self.assertEqual(ledger.read(places), {"places": {}})
        self.run_command("gedcom")
        ged = (self.folder / "tree.ged").read_text(encoding="utf-8")
        self.assertEqual(ged.count(" INDI\n"), 5)
        self.assertNotIn("Marten Loom", ged)
        self.assertNotIn("Matias Loom", ged)

    def test_untrusted_record_text_survives_without_terminating_data_block(self):
        example = '</script><img src="https://example.test/"> Žiema'
        self.case["sources"]["S1"]["reading"] = example
        family.save(self.path, self.case)
        self.run_command("report")
        self.assertEqual(self.report()["case"]["sources"]["S1"]["reading"], example)
        self.assertNotIn(example, (self.folder / "index.html").read_text(encoding="utf-8"))

    def test_undetermined_evidence_cannot_carry_a_decision(self):
        for row in self.case["claims"]["C1"]["evidence"]:
            row["form"] = "undetermined"
        with self.assertRaises(ValueError):
            ledger.review(self.case, self.folder, ["C1"], "Fictional")

    def test_birth_parent_born_after_child(self):
        self.case["claims"]["C13"]["date"] = "1900"
        with self.assertRaisesRegex(ValueError, "older"):
            ledger.review(self.case, self.folder, ["C13"], "Fictional")

    def test_prompt_output_contains_no_case_data(self):
        family.save(self.path, self.case)
        items = family.prompts()
        self.assertEqual(len(items), 16)
        for i, item in enumerate(items, 1):
            self.assertTrue(item["name"].startswith(f"{i:02} · "))
            self.assertEqual(self.run_command("prompt", number=i).strip(), item["text"])
            self.assertNotIn("Reedmere", item["text"])
        self.assertEqual(self.report()["prompts"], items)
        with self.assertRaises(ValueError):
            self.run_command("prompt", number=0)
