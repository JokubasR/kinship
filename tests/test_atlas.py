import unittest
from copy import deepcopy

from lineage import atlas, ledger


class AtlasTest(unittest.TestCase):
    def setUp(self):
        self.case = ledger.empty()
        self.case["people"] = {f"P{i}": dict(label=f"Reader {i}", living="deceased")
                               for i in range(1, 8)}
        self.case["questions"]["Q1"] = dict(person="P1", ask="Who lived here?", next="Check address",
                                            hypotheses=["Another household"], priority=1, status="open")
        self.case["sources"]["S1"] = dict(citation="Invented register", locator="Row 8", origin="R1",
                                           kind="original", accessed="2026-01-01", reading="Omit transcript",
                                           url="https://example.test/record")
        self.place = dict(lat=55.4, lon=23.7, precision="region")
        self.config = dict(places={"Mill": self.place})

    def claim(self, cid, pid="P1", kind="residence", **data):
        self.case["claims"][cid] = dict(
            question="Q1", person=pid, type=kind, assessment="support", analysis="Omit analysis",
            scope="One book", challenge="Namesake?", evidence=[
                dict(source="S1", text="Omit quote", informant="Scribe", knowledge="unknown",
                     bearing="supports", form="direct")
            ], **data)

    def build(self):
        states, _ = ledger.validate(self.case)
        return atlas.build(self.case, states, self.config)

    def test_exact_place_only_and_empty_case(self):
        self.assertEqual(atlas.build(ledger.empty(), {}, {"places": {}}),
                         dict(focus="", places=[], unmapped=[]))
        self.claim("C1", kind="birth", place="mill")
        self.claim("C2", kind="death", date="1920")
        self.claim("C3", kind="name", value="Reader", place="Mill")
        self.assertEqual(self.build(), dict(focus="Reader 1", places=[], unmapped=["C1"]))

    def test_only_map_fields_and_source_locators_are_included(self):
        self.claim("C1", kind="event", value="Moved", place="Mill", date="about 1890")
        self.config["events"] = {"C1": dict(side="mother", distance=2, detail="Near the river")}
        before = deepcopy(self.case)
        place, = self.build()["places"]
        event, = place.pop("events")
        self.assertEqual(place, dict(self.place, name="Mill", region="", note=""))
        self.assertEqual(event, dict(
            claim="C1", person="Reader 1", pid="P1", year="about 1890", kind="Moved",
            state="ready", candidate=True, side="mother", distance=2, detail="Near the river",
            sources=[dict(id="S1", citation="Invented register", locator="Row 8",
                          url="https://example.test/record", bearing="supports")]))
        self.assertEqual(self.case, before)

    def test_only_accepted_birth_paths_and_both_sides_of_shared_ancestor(self):
        for i, (child, parent, role) in enumerate((
            ("P1", "P2", "birth mother"), ("P1", "P3", "birth father"),
            ("P2", "P4", "birth father"), ("P3", "P4", "birth father"),
            ("P1", "P5", "step"), ("P1", "P6", "adoptive"), ("P2", "P7", "birth mother")
        ), 1):
            self.claim(f"C{i}", child, "parent", target=parent, role=role)
        ledger.review(self.case, None, [f"C{i}" for i in range(1, 7)], "Fictional")
        for i in range(1, 8):
            self.claim(f"C{10+i}", f"P{i}", place="Mill")
        events = self.build()["places"][0]["events"]
        self.assertEqual([(e["side"], e["distance"]) for e in events], [
            ("other", 0), ("mother", 1), ("father", 1), ("both", 2),
            ("other", None), ("other", None), ("other", None)])
        self.config["focus"] = "P2"
        result = self.build()
        self.assertEqual(result["focus"], "Reader 2")
        self.assertEqual(result["places"][0]["events"][3]["side"], "father")

    def test_map_overrides_cannot_promote_evidence_or_hide_place_uncertainty(self):
        self.claim("C1", kind="birth", date="1890-06-02", place="Mill")
        self.claim("C2", kind="partner", target="P2")
        self.claim("C3", kind="death", place="Mill")
        self.case["claims"]["C3"].update(assessment="reject", resolution="Another person")
        self.case["claims"]["C3"]["evidence"][0]["bearing"] = "challenges"
        ledger.review(self.case, None, ["C1", "C2", "C3"], "Fictional")
        self.config["events"] = {"C1": dict(candidate=False), "C2": dict(place="Mill", candidate=True),
                                 "C3": dict(place="Mill")}
        born, partner = self.build()["places"][0]["events"]
        self.assertEqual((born["year"], born["candidate"]), ("1890", False))
        self.assertEqual((partner["state"], partner["candidate"]), ("accepted", True))
        self.place["candidate"] = True
        self.assertTrue(self.build()["places"][0]["events"][0]["candidate"])
        self.place["candidate"] = False
        self.case["claims"]["C1"]["analysis"] += " Correction."
        born = self.build()["places"][0]["events"][0]
        self.assertEqual((born["state"], born["candidate"]), ("revisit", True))

    def test_invalid_shapes_references_coordinates_and_urls(self):
        self.claim("C1", place="Mill")
        states, _ = ledger.validate(self.case)
        bad = [None, {}, {"places": []}, dict(self.config, focus="P99"),
               dict(self.config, events={"C99": {}}), dict(self.config, events=[])]
        for field, value in (("lat", 91), ("lon", -181), ("lat", True), ("lon", float("nan")),
                             ("precision", "unknown"), ("url", "file:///test"), ("url", "https://"),
                             ("url", "https://a:b@example.test"), ("candidate", 1), ("extra", "text")):
            bad.append(dict(places={"Mill": {**self.place, field: value}}))
        for event in ({"distance": True}, {"distance": -1}, {"side": "x"}, {"candidate": "true"},
                      {"place": "Unknown"}, {"state": "accepted"}):
            bad.append(dict(self.config, events={"C1": event}))
        for config in bad:
            with self.subTest(config=config), self.assertRaises(ValueError):
                atlas.build(self.case, states, config)
