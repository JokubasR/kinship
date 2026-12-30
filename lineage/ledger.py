"""Research ledger. Structural checks cannot determine historical truth."""
import hashlib
import json
import re
from collections import defaultdict
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit


def empty():
    return dict(version=1, people={}, questions={}, sources={}, searches={}, claims={})


def require(test, message):
    if not test:
        raise ValueError(message)


def string(value):
    return isinstance(value, str) and bool(value.strip())


def fields(item, label, required, optional="", extra=""):
    require(isinstance(item, dict), f"{label} must be an object")
    for key in required.split():
        require(string(item.get(key)), f"{label} needs {key}")
    for key in optional.split():
        require(key not in item or string(item[key]), f"{label} invalid {key}")
    unknown = set(item) - set(f"{required} {optional} {extra}".split())
    require(not unknown, f"{label} unexpected fields {sorted(unknown)}")


def choices(item, label, **options):
    for key, values in options.items():
        require(item[key] in values.split(), f"{label} {key} must be one of {values}")


def strings(values, label):
    require(isinstance(values, list) and all(map(string, values)), f"{label} needs a string list")
    require(len(values) == len(set(values)), f"{label} has duplicates")
    return values


def day(value, label):
    try:
        require(date.fromisoformat(value).isoformat() == value, label)
    except ValueError:
        raise ValueError(f"{label} needs a valid YYYY-MM-DD date") from None


def file_hash(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def read(path):
    def unique(pairs):
        obj = dict(pairs)
        require(len(obj) == len(pairs), "Duplicate JSON key. Keep IDs and fields unique.")
        return obj
    return json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=unique)


def check_source(key, source, folder):
    fields(source, key, "citation locator accessed kind origin reading",
           "url file sha256 language translation restrictions ai history")
    day(source["accessed"], key)
    choices(source, key, kind="original derivative authored")
    if "url" in source:
        link = urlsplit(source["url"])
        require(link.scheme in ("https", "http") and link.hostname and link.username is None,
                f"{key} invalid source URL")
    if "file" in source or "sha256" in source:
        require("file" in source and "sha256" in source, f"{key} needs file and sha256")
        path = (folder / source["file"]).resolve()
        require(path.is_relative_to(folder.resolve() / "originals") and path.is_file(),
                f"{key} missing original or outside originals/")
        require(file_hash(path) == source["sha256"], f"{key} original has changed")


def check_claim(key, claim, case):
    fields(claim, key, "question person type assessment",
           "value date place target role analysis scope challenge resolution ai",
           "evidence depends reviews")
    require(claim["question"] in case["questions"], f"{key} unknown question")
    require(claim["person"] in case["people"], f"{key} unknown person")
    choices(claim, key, assessment="pending support reject",
            type="name birth death event residence parent partner identity")
    kind = claim["type"]
    if kind in ("parent", "partner", "identity"):
        require(claim.get("target") in case["people"] and claim["target"] != claim["person"],
                f"{key} unknown target or self-link")
    else:
        require("target" not in claim, f"{key} unexpected target")
    if kind == "parent":
        require(claim.get("role") in ("birth mother", "birth father", "step", "adoptive",
                                      "guardian", "foster", "unspecified"), f"{key} invalid role")
    else:
        require("role" not in claim, f"{key} unexpected role")
    if kind in ("name", "event"):
        require("value" in claim, f"{key} needs value")
    if kind in ("birth", "death", "residence"):
        require("date" in claim or "place" in claim, f"{key} needs date or place")
    for dep in strings(claim.get("depends", []), key):
        require(dep in case["claims"], f"{key} unknown dependency {dep}")
    evidence = claim.get("evidence")
    require(isinstance(evidence, list) and evidence, f"{key} needs evidence")
    for row in evidence:
        fields(row, key, "source text informant knowledge bearing form", "note")
        require(row["source"] in case["sources"], f"{key} unknown source {row['source']}")
        choices(row, key, knowledge="firsthand secondhand unknown",
                bearing="supports challenges context", form="direct indirect negative undetermined")
        if row["form"] == "negative":
            require("note" in row, f"{key} explain expected coverage for negative evidence")
    reviews = claim.get("reviews", [])
    require(isinstance(reviews, list), f"{key} reviews must be a list")
    for review in reviews:
        fields(review, key, "by date decision fingerprint")
        day(review["date"], key)
        choices(review, key, decision="accept reject")
        require(re.fullmatch("[a-f0-9]{64}", review["fingerprint"]), f"{key} invalid fingerprint")


def digest(value):
    payload = json.dumps(value, sort_keys=True, ensure_ascii=False).encode()
    return hashlib.sha256(payload).hexdigest()


def assess(case):
    """Bind review to the actual reasoning, readings, subjects and prerequisite decisions."""
    states, hashes, active = {}, {}, set()

    def visit(key):
        if key in states:
            return
        require(key not in active, f"{key} circular claim dependency")
        active.add(key)
        c = case["claims"][key]
        deps = c.get("depends", [])
        for dep in deps:
            visit(dep)
        hashes[key] = digest([
            key, {k: v for k, v in c.items() if k != "reviews"},
            case["questions"][c["question"]]["ask"],
            [case["people"][c[k]] for k in ("person", "target") if k in c],
            [case["sources"][e["source"]] for e in c["evidence"]],
            [hashes[d] for d in deps],
        ])
        active.remove(key)
        verdict = {"support": "accept", "reject": "reject"}.get(c["assessment"])
        bearings = {e["bearing"] for e in c["evidence"] if e["form"] != "undetermined"}
        conflict = any(e["bearing"] == "challenges" for e in c["evidence"]) and "resolution" not in c
        ready = (verdict and ("supports" if verdict == "accept" else "challenges") in bearings
                 and not conflict and all(k in c for k in ("analysis", "scope", "challenge"))
                 and all(states[d] == "accepted" for d in deps))
        state = "ready" if ready else "disputed" if conflict else "pending"
        if c.get("reviews"):
            last = c["reviews"][-1]
            if ready and last["fingerprint"] == hashes[key] and last["decision"] == verdict:
                state = "accepted" if verdict == "accept" else "rejected"
            else:
                state = "revisit"
        states[key] = state

    for key in case["claims"]:
        visit(key)
    return states, hashes


def check_tree(case, states):
    parents, unique, dates = defaultdict(set), {}, {}
    birth_pairs = set()
    for key, state in states.items():
        if state != "accepted":
            continue
        claim = case["claims"][key]
        person, kind = claim["person"], claim["type"]
        if kind == "parent":
            parents[person].add(claim["target"])
            kind = claim["role"]
        if kind in ("birth", "death", "birth mother", "birth father", "name"):
            token = person, kind
            require(token not in unique, f"{key} competing accepted {kind} for {person}")
            unique[token] = key
        if kind in ("birth mother", "birth father"):
            pair = person, claim["target"]
            require(pair not in birth_pairs,
                    f"{key} conflicting accepted birth roles for {person} and {claim['target']}")
            birth_pairs.add(pair)
        if kind == "death":
            require(case["people"][person]["living"] == "deceased", f"{key} death conflicts with living status")
        if kind in ("birth", "death") and re.fullmatch(r"[0-9]{4}(-[0-9]{2}){0,2}", claim.get("date", "")):
            raw = claim["date"]
            day(raw + "-01" * (2 - raw.count("-")), key)
            dates[person, kind] = raw
    seen, active = set(), set()

    def visit(person):
        if person in seen:
            return
        require(person not in active, f"Ancestor cycle at {person}")
        active.add(person)
        for parent in parents.get(person, []):
            visit(parent)
        active.remove(person)
        seen.add(person)

    for person in case["people"]:
        visit(person)
        birth = dates.get((person, "birth"))
        death = dates.get((person, "death"))
        if birth and death:
            # Compare ISO dates only to the precision common to both records.
            precision = min(len(birth), len(death))
            require(birth[:precision] <= death[:precision], f"{person} death precedes birth")
    for child, parent in birth_pairs:
        born = dates.get((child, "birth"))
        prior = dates.get((parent, "birth"))
        if born and prior:
            require(prior[:4] < born[:4], f"Birth parent {parent} must be older than {child}")


def validate(case, folder=Path(".")):
    require(isinstance(case, dict) and set(case) == set(empty()) and case["version"] == 1,
            "Expected version 1 with people, questions, sources, searches and claims")
    for group, prefix in dict(people="P", questions="Q", sources="S", searches="L", claims="C").items():
        require(isinstance(case[group], dict), f"{group} must be an object")
        for key in case[group]:
            require(re.fullmatch(prefix + r"[0-9]+", key), f"{key} invalid ID in {group}")
    for k, p in case["people"].items():
        fields(p, k, "label living", extra="aliases")
        choices(p, k, living="unknown living deceased")
        strings(p.get("aliases", []), k)
    for k, q in case["questions"].items():
        fields(q, k, "person ask next status", extra="hypotheses priority")
        require(q["person"] in case["people"], f"{k} unknown person")
        choices(q, k, status="open blocked closed")
        require(type(q.get("priority")) is int and q["priority"] > 0, f"{k} needs a positive priority")
        require(strings(q.get("hypotheses"), k), f"{k} needs hypotheses")
    for k, s in case["sources"].items():
        check_source(k, s, folder)
    for k, log in case["searches"].items():
        fields(log, k, "question date where query scope outcome note", extra="sources")
        require(log["question"] in case["questions"], f"{k} unknown question")
        day(log["date"], k)
        choices(log, k, outcome="found partial blocked no-match")
        refs = strings(log.get("sources"), k)
        require(all(s in case["sources"] for s in refs), f"{k} unknown source")
        require(log["outcome"] != "found" or refs, f"{k} found needs a source")
    for k, c in case["claims"].items():
        check_claim(k, c, case)
    states, hashes = assess(case)
    check_tree(case, states)
    return states, hashes


def review(case, folder, keys, reviewer):
    require(string(reviewer), "Identify the human reviewer")
    # Later claims can depend on staged decisions. A failed batch leaves history intact.
    states, hashes = validate(case, folder)
    staged = dict(case, claims=case["claims"].copy())
    decisions = []
    for key in keys:
        require(key in staged["claims"], f"Unknown claim {key}")
        c = staged["claims"][key]
        decision = {"support": "accept", "reject": "reject"}.get(c["assessment"])
        # A stale review is eligible only if it meets today's requirements from scratch.
        staged["claims"][key] = dict(c, reviews=[])
        eligible = assess(staged)[0][key] == "ready"
        require(eligible and states[key] in ("ready", "revisit"),
                f"{key} is {states[key]}. Check assessment, evidence, conflicts, reasoning and prerequisites.")
        record = dict(by=reviewer, date=date.today().isoformat(), decision=decision, fingerprint=hashes[key])
        staged["claims"][key]["reviews"] = [*c.get("reviews", []), record]
        decisions.append((key, record))
        states, hashes = validate(staged, folder)
    for key, record in decisions:
        case["claims"][key].setdefault("reviews", []).append(record)
    return states
