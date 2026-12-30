import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory

from lineage import ledger


EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "case.json"


class LedgerTest(unittest.TestCase):
    def setUp(self):
        self.case = ledger.read(EXAMPLE)

    @property
    def claims(self):
        return self.case["claims"]

    def states(self):
        return ledger.validate(self.case, EXAMPLE.parent)[0]

    def review(self, *keys):
        return ledger.review(self.case, EXAMPLE.parent, keys, "Fictional test reader")

    def test_example_keeps_both_father_candidates_open(self):
        states = self.states()
        self.assertEqual(sum(s == "accepted" for s in states.values()), 12)
        self.assertEqual({k for k, s in states.items() if s == "disputed"}, {"C5", "C6"})
        for key in ("C5", "C6"):
            self.claims[key]["assessment"] = "support"
            with self.assertRaisesRegex(ValueError, "disputed"):
                self.review(key)

    def test_correction_reopens_only_affected_claims_and_preserves_history(self):
        before = self.states()
        prior = deepcopy(self.claims["C1"]["reviews"])
        self.case["sources"]["S2"]["reading"] += " [postscript illegible]"
        after = self.states()
        self.assertEqual({k for k in before if before[k] != after[k]}, {"C1", "C7", "C12"})
        self.assertEqual(after["C1"], "revisit")
        reviewed = self.review("C1")
        self.assertEqual(reviewed["C1"], "accepted")
        self.assertEqual(reviewed["C7"], "revisit")
        history = self.claims["C1"]["reviews"]
        self.assertEqual(history[:-1], prior)
        self.assertNotEqual(history[-1]["fingerprint"], prior[-1]["fingerprint"])

    def test_prior_acceptance_cannot_bypass_missing_reasoning_or_new_conflict(self):
        del self.claims["C1"]["challenge"]
        self.claims["C2"]["evidence"][1]["bearing"] = "challenges"
        for key in ("C1", "C2"):
            self.assertEqual(self.states()[key], "revisit")
            with self.assertRaises(ValueError):
                self.review(key)

    def test_prerequisites_must_be_reviewed_again_in_order(self):
        self.claims["C1"]["depends"] = ["C8"]
        self.claims["C3"]["depends"] = ["C1"]
        self.review("C1", "C3")
        self.claims["C8"]["analysis"] += " The signature is clear."
        states = self.states()
        for key in ("C8", "C1", "C3"):
            self.assertEqual(states[key], "revisit")
        with self.assertRaises(ValueError):
            self.review("C3")
        self.review("C8")
        self.assertEqual(self.states()["C1"], "revisit")
        self.assertEqual(self.review("C1", "C3")["C3"], "accepted")

    def test_rejection_does_not_satisfy_a_dependency(self):
        self.claims["C5"].update(assessment="reject", resolution="Fictional test resolution.")
        self.claims["C1"]["depends"] = ["C5"]
        self.assertEqual(self.review("C5")["C5"], "rejected")
        with self.assertRaises(ValueError):
            self.review("C1")

    def test_copied_review_is_bound_to_original_claim_id(self):
        self.claims["C90"] = deepcopy(self.claims["C1"])
        states = self.states()
        self.assertEqual(states["C1"], "accepted")
        self.assertEqual(states["C90"], "revisit")

    def test_identical_labels_do_not_merge_people_or_transfer_reviews(self):
        self.case["people"]["P90"] = deepcopy(self.case["people"]["P2"])
        self.claims["C1"]["target"] = "P90"
        self.assertEqual(self.states()["C1"], "revisit")
        self.assertEqual(self.states()["C8"], "accepted")

    def test_review_requires_a_reviewer_and_ready_claim(self):
        self.claims["C1"].pop("reviews")
        self.assertEqual(self.states()["C1"], "ready")
        with self.assertRaises(ValueError):
            ledger.review(self.case, EXAMPLE.parent, ["C1"], " ")
        self.claims["C1"]["assessment"] = "pending"
        with self.assertRaises(ValueError):
            self.review("C1")

    def test_failed_batch_leaves_prior_history_and_unreviewed_claims_intact(self):
        self.claims["C1"]["analysis"] += " Revised."
        self.claims["C2"].pop("reviews")
        before = deepcopy(self.case)
        with self.assertRaisesRegex(ValueError, "C5 is disputed"):
            self.review("C1", "C2", "C5")
        self.assertEqual(self.case, before)

    def test_reference_checks(self):
        for record, field, value in (
            (self.case["questions"]["Q1"], "person", "P99"),
            (self.case["searches"]["L1"], "question", "Q99"),
            (self.case["searches"]["L1"], "sources", ["S99"]),
            (self.claims["C1"], "question", "Q99"),
            (self.claims["C1"], "person", "P99"),
            (self.claims["C1"], "target", "P99"),
            (self.claims["C1"], "target", "P1"),
            (self.claims["C1"]["evidence"][0], "source", "S99"),
        ):
            with self.subTest(field=field, value=value):
                old = record[field]
                record[field] = value
                with self.assertRaises(ValueError):
                    self.states()
                record[field] = old
        self.claims["C1"]["depends"] = ["C99"]
        with self.assertRaisesRegex(ValueError, "unknown dependency"):
            self.states()

    def test_claim_dependency_cycle(self):
        self.claims["C1"]["depends"] = ["C2"]
        self.claims["C2"]["depends"] = ["C1"]
        with self.assertRaisesRegex(ValueError, "circular claim dependency"):
            self.states()

    def test_competing_accepted_birth_fathers_are_refused(self):
        for key in ("C5", "C6"):
            self.claims[key].update(assessment="support", resolution="Fictional test resolution.")
        self.review("C5")
        before = deepcopy(self.case)
        with self.assertRaisesRegex(ValueError, "competing accepted birth father"):
            self.review("C6")
        self.assertEqual(self.case, before)

    def test_two_birth_roles_for_one_parent_child_pair_are_refused(self):
        self.claims["C2"]["target"] = self.claims["C1"]["target"]
        with self.assertRaisesRegex(ValueError, "conflicting accepted birth roles"):
            self.review("C2")

    def test_step_and_adoptive_parents_can_coexist_with_birth_parents(self):
        self.claims["C90"] = dict(self.claims["C1"], target="P6", role="step", reviews=[])
        self.claims["C91"] = dict(self.claims["C1"], target="P7", role="adoptive", reviews=[])
        states = self.review("C90", "C91")
        for key in ("C1", "C2", "C90", "C91"):
            self.assertEqual(states[key], "accepted")

    def test_shared_ancestor_is_allowed_but_ancestor_cycle_is_refused(self):
        # Two paths from P1 through P2 and P3 to P4.
        self.claims["C90"] = dict(self.claims["C3"], person="P3", reviews=[])
        self.assertEqual(self.review("C90")["C90"], "accepted")
        self.claims["C91"] = dict(self.claims["C3"], person="P4", target="P1", reviews=[])
        with self.assertRaisesRegex(ValueError, "Ancestor cycle"):
            self.review("C91")

    def test_death_before_birth_is_refused(self):
        for death in ("1891", "1892-05", "1892-06-13"):
            with self.subTest(death=death):
                self.claims["C90"] = dict(self.claims["C12"], type="death", date=death, reviews=[])
                with self.assertRaisesRegex(ValueError, "death .*birth"):
                    self.review("C90")

    def test_overlapping_partial_dates_and_same_day_death_are_possible(self):
        for death in ("1892", "1892-06", "1892-06-14", "about 1892"):
            with self.subTest(death=death):
                self.claims["C90"] = dict(self.claims["C12"], type="death", date=death, reviews=[])
                self.assertEqual(self.review("C90")["C90"], "accepted")

    def test_month_only_birth_does_not_hide_an_earlier_death_month(self):
        self.claims["C12"]["date"] = "1892-06"
        self.claims["C90"] = dict(self.claims["C12"], type="death", date="1892-05-31", reviews=[])
        with self.assertRaisesRegex(ValueError, "death .*birth"):
            self.review("C12", "C90")

    def test_search_outcome_is_distinct_from_negative_evidence(self):
        log = self.case["searches"]["L8"]
        self.assertEqual(log["outcome"], "no-match")
        self.states()
        log["outcome"] = "blocked"
        self.states()
        log["outcome"] = "found"
        with self.assertRaisesRegex(ValueError, "found needs a source"):
            self.states()
        log["outcome"] = "no-match"
        self.claims["C1"]["evidence"][0]["form"] = "negative"
        with self.assertRaisesRegex(ValueError, "expected coverage"):
            self.states()

    def test_duplicate_keys_do_not_silently_overwrite_evidence(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "case.json"
            path.write_text('{"sources": {"S1": {}, "S1": {}}}', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Duplicate JSON key"):
                ledger.read(path)

    def test_original_must_remain_inside_originals_and_match_its_checksum(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            originals = folder / "originals"
            originals.mkdir()
            inside = originals / "page.txt"
            outside = folder / "other.txt"
            for path in (inside, outside):
                path.write_bytes(b"fictional page")
            (originals / "link").symlink_to(outside)
            source = self.case["sources"]["S1"]
            source.update(file="originals/page.txt", sha256=ledger.file_hash(inside))
            ledger.validate(self.case, folder)
            for path in ("originals/../other.txt", "originals/link", "originals/missing"):
                with self.subTest(path=path):
                    source["file"] = path
                    with self.assertRaises(ValueError):
                        ledger.validate(self.case, folder)
            source["file"] = "originals/page.txt"
            inside.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "original has changed"):
                ledger.validate(self.case, folder)

    def test_rejects_unsuitable_source_urls(self):
        for url in ("file:///tmp/page", "javascript:void(0)", "https://name:secret@example.test"):
            with self.subTest(url=url):
                self.case["sources"]["S1"]["url"] = url
                with self.assertRaises(ValueError):
                    self.states()
