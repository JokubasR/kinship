"""Private family history project. All commands work offline."""
import argparse
import json
import os
import re
import sys
import tempfile
from datetime import datetime
from pathlib import Path

from lineage import atlas, ledger
from lineage.gedcom import export


ROOT = Path(__file__).resolve().parent
PROMPTS = ROOT / ".agents/skills/genealogy-research/references/prompts.md"


def prompts():
    intro, *parts = PROMPTS.read_text(encoding="utf-8").strip().split("\n## ")
    rules = intro.split("\n", 1)[1].strip()
    return [{"name": title, "text": rules + "\n\n" + body.strip()}
            for title, body in (part.split("\n", 1) for part in parts)]


def page(template, payload):
    data = json.dumps(payload, ensure_ascii=False, separators=(",", ":"), allow_nan=False)
    html = (ROOT / "lineage" / template).read_text(encoding="utf-8")
    return html.replace("/*DATA*/", data.replace("<", "\\u003c"))


def render(case, states, demo=False):
    return page("report.html", dict(case=case, states=states, prompts=prompts(), demo=demo))


def render_map(points, demo=False):
    base = ledger.read(ROOT / "lineage/basemap.json")
    return page("map.html", dict(**points, base=base, demo=demo))


def write(path, content):
    with tempfile.NamedTemporaryFile(dir=path.parent, mode="w", encoding="utf-8", delete=False) as out:
        out.write(content)
    os.replace(out.name, path)


def save(path, case):
    write(path, json.dumps(case, ensure_ascii=False, indent=2) + "\n")


def snapshot(path):
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
    backup = path.parent / "snapshots" / f"{path.stem}-{stamp}.json"
    backup.parent.mkdir(exist_ok=True, mode=0o700)
    write(backup, path.read_text(encoding="utf-8"))
    places = path.with_name("places.json")
    if places.is_file():
        write(backup.with_name(f"places-{stamp}.json"), places.read_text(encoding="utf-8"))
    print("Snapshot saved in", backup)


def upcoming(case, states):
    for status in ("revisit", "disputed", "ready"):
        ids = [cid for cid, value in states.items() if value == status]
        if ids:
            print(f"{status.capitalize()} ·", ", ".join(ids))
    queue = sorted(case["questions"].items(), key=lambda pair: pair[1]["priority"])
    for status in ("open", "blocked"):
        for key, q in queue:
            if q["status"] == status:
                print(f"{status.capitalize()} · {key} · {q['ask']}\nNext · {q['next']}")
                return
    print("No open questions. Choose one event and the nearest uncertain relationship.")


def run(args, folder):
    if args.command == "demo":
        example = ROOT / "examples"
        case = ledger.read(example / "case.json")
        states, _ = ledger.validate(case, example)
        points = atlas.build(case, states, ledger.read(example / "places.json"))
        output = example / "index.html"
        write(output, render(case, states, demo=True))
        write(example / "map.html", render_map(points, demo=True))
        print("Fictional example ·", output)
        return
    if args.command == "prompt":
        items = prompts()
        if args.number is None:
            print("\n".join(p["name"] for p in items))
        else:
            ledger.require(1 <= args.number <= len(items), "Unknown prompt number")
            print(items[args.number - 1]["text"])
        return
    path = folder / "case.json"
    locations = folder / "places.json"
    if args.command == "init":
        folder.mkdir(exist_ok=True, mode=0o700)
        for sub in ("originals", "notes", "snapshots"):
            (folder / sub).mkdir(exist_ok=True, mode=0o700)
        if not path.exists():
            save(path, ledger.empty())
            print("Created empty case.")
        else:
            print("Existing case preserved.")
        if not locations.exists():
            save(locations, {"places": {}})
    ledger.require(path.is_file(), "Start with python3 family.py init")
    if args.command == "snapshot":
        snapshot(path)
        return
    if args.command == "preserve":
        source = args.file
        ledger.require(source.is_file(), "Choose one original file")
        ledger.require(re.fullmatch(r"S[0-9]+", args.source), "Use a source ID such as S1")
        ext = source.suffix.lower()
        ledger.require(not ext or re.fullmatch(r"\.[a-z0-9]+", ext), "Unusual file extension")
        dest = folder / "originals" / (args.source + ext)
        with source.open("rb") as src, dest.open("xb") as out:
            for chunk in iter(lambda: src.read(1024 * 1024), b""):
                out.write(chunk)
        print(json.dumps({"file": dest.relative_to(folder).as_posix(), "sha256": ledger.file_hash(dest)}))
        return
    case = ledger.read(path)
    states, _ = ledger.validate(case, folder)
    config = ledger.read(locations) if locations.is_file() else {"places": {}}
    points = atlas.build(case, states, config)
    if args.command == "review":
        states = ledger.review(case, folder, args.ids, args.by)
        points = atlas.build(case, states, config)
        snapshot(path)
        save(path, case)
        for key in args.ids:
            print(key, states[key])
    print(f"Checked {len(case['people'])} people, {len(case['sources'])} sources, "
          f"{len(case['searches'])} searches, {len(states)} claims.")
    if args.command in ("check", "next", "review"):
        upcoming(case, states)
    if args.command in ("init", "review", "report"):
        output = folder / "index.html"
        write(output, render(case, states))
        print("Confidential case report ·", output)
    if args.command in ("init", "review", "report", "map"):
        output = folder / "map.html"
        write(output, render_map(points))
        print(f"Confidential map · {len(points['places'])} places ·", output)
    if points["unmapped"]:
        print("Missing coordinates in private/places.json ·", ", ".join(points["unmapped"]))
    if args.command == "gedcom":
        text, warnings = export(case, {k for k, v in states.items() if v == "accepted"})
        output = folder / "tree.ged"
        write(output, text)
        print("Private GEDCOM ·", output)
        print("\n".join(warnings))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, help_text in [
        ("init", "Create a private empty case or reopen the current one"),
        ("demo", "Regenerate the fictional example without reading the private case"),
        ("snapshot", "Back up the case before editing"),
        ("check", "Validate evidence, reviews, references and tree"),
        ("next", "Show review queue and highest-priority research question"),
        ("report", "Regenerate the confidential offline report and map"),
        ("map", "Rebuild the offline map from the case and private/places.json"),
        ("gedcom", "Export a confidential subset of reviewed conclusions"),
    ]:
        sub.add_parser(name, help=help_text)
    sub.add_parser("prompt", help="List prompts or print one").add_argument("number", nargs="?", type=int)
    keep = sub.add_parser("preserve", help="Copy an original and print its file reference")
    keep.add_argument("source")
    keep.add_argument("file", type=Path)
    review = sub.add_parser("review", help="Record a human decision on the assessed claims")
    review.add_argument("ids", nargs="+")
    review.add_argument("--by", required=True, help="Human reviewer or alias")
    os.umask(0o077)
    try:
        run(parser.parse_args(), ROOT / "private")
    except (ValueError, OSError) as exc:
        sys.exit(f"Could not complete the command. {exc}")


if __name__ == "__main__":
    main()
