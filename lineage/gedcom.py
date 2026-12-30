"""One-way, confidential GEDCOM 5.5.1 projection of a validated case."""

import re
from collections import defaultdict
from datetime import date


_MONTHS = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
_ROLES = {"birth father": "HUSB", "birth mother": "WIFE"}


def _text(value: str) -> str:
    # Do not let a newline or literal at sign introduce a tag or pointer.
    clean = "".join(c if c.isprintable() else " " for c in value)
    return " ".join(clean.split()).replace("@", "@@")


def _date(value: str) -> str:
    if re.fullmatch(r"[0-9]{4}(?:-[0-9]{2}(?:-[0-9]{2})?)?", value):
        parts = value.split("-")
        try:
            d = date.fromisoformat("-".join((parts + ["01", "01"])[:3]))
        except ValueError:
            pass  # Keep the text, without asserting a Gregorian interpretation.
        else:
            fields = [str(d.day), _MONTHS[d.month - 1], parts[0]]
            return " ".join(fields[-len(parts):])
    return f"({value})" if value else ""


def _title(value: str) -> list[str]:
    """Split citation text without breaking an escaped at sign or UTF-8 character."""
    lines = []
    line = "1 TITL "
    for token in re.findall(r"@@|.", _text(value)):
        if len((line + token).encode()) > 253:
            lines.append(line.rstrip())
            line = "2 CONC " + (" " if line.endswith(" ") else "")
        line += token
    return lines + [line]


def export(case: dict, accepted: set[str]) -> tuple[str, list[str]]:
    """Render the caller's currently accepted claims, returning text and warnings."""
    warnings = ["Confidential export. Citations, URLs and free text may disclose private details."]
    facts = defaultdict(list)
    names = defaultdict(list)
    for cid, claim in case["claims"].items():
        if cid not in accepted:
            continue
        person = claim["person"]
        if claim["type"] == "name":
            name = _text(claim.get("value") or "")
            if not name or len(name) > 120 or len(name.encode()) > 246 or re.search(r"[/,@\d]", name):
                warnings.append(f"{cid} omitted because the name cannot be represented safely.")
                continue
            names[person].append((name, claim))
        else:
            facts[person].append((cid, claim))

    people = [p for p, data in case["people"].items() if data["living"] == "deceased" and names[p]]
    ids = {p: f"@I{i}@" for i, p in enumerate(people, 1)}
    skipped = len(case["people"]) - len(people)
    if skipped:
        warnings.append(f"Omitted {skipped} people due to living status or missing exportable names.")
    if not ids:
        warnings.append("No eligible people. Only the header, submitter and trailer were produced.")

    sources = {}

    def cite(level, claims):
        used = set()
        for claim in claims:
            for item in claim["evidence"]:
                sid = item["source"]
                if item["bearing"] != "supports" or sid in used:
                    continue
                used.add(sid)
                source = case["sources"][sid]
                ref = sources.setdefault(sid, f"@S{len(sources) + 1}@")
                yield f"{level} SOUR {ref}"
                locator = _text(source["locator"])
                if locator and len(locator.encode()) <= 246:
                    yield f"{level + 1} PAGE {locator}"

    records = {}
    parent_links = defaultdict(list)
    for person in people:
        lines = records[person] = [f"0 {ids[person]} INDI"]
        for name, claim in names[person]:
            lines.append(f"1 NAME {name}")
            lines.extend(cite(2, [claim]))
        for cid, claim in facts[person]:
            kind = claim["type"]
            if kind == "parent" and claim.get("role") in _ROLES:
                parent_links[person].append(claim)
            elif kind in ("birth", "death"):
                tag = "BIRT" if kind == "birth" else "DEAT"
                details = []
                when = _date(_text(claim.get("date") or ""))
                place = _text(claim.get("place") or "")
                for field, value, limit in (("DATE", when, 35), ("PLAC", place, 120)):
                    if len(value) > limit or len(value.encode()) > 246:
                        warnings.append(f"{cid} omitted overlong {field} field.")
                    elif value:
                        details.append(f"2 {field} {value}")
                lines.append(f"1 {tag}" if details else f"1 {tag} Y")
                lines.extend(details)
                lines.extend(cite(2, [claim]))
            else:
                warnings.append(f"{cid} omitted because this {kind} claim is outside the export subset.")

    families = []
    spouse_links = defaultdict(list)
    for child, claims in parent_links.items():
        family = f"@F{len(families) + 1}@"
        lines = [f"0 {family} FAM"]
        included = []
        for role, tag in _ROLES.items():
            links = [c for c in claims if c["role"] == role]
            targets = {c["target"] for c in links}
            if not targets:
                continue
            conflicting = any(c["target"] in targets and c["role"] != role for c in claims)
            if conflicting or child in targets or len(targets) != 1 or not targets.issubset(ids):
                warnings.append(f"Omitted ambiguous or ineligible {role} link for {child}.")
                continue
            parent = next(iter(targets))
            lines.append(f"1 {tag} {ids[parent]}")
            spouse_links[parent].append(f"1 FAMS {family}")
            included.extend(links)
        if included:
            lines.append(f"1 CHIL {ids[child]}")
            lines.extend(cite(1, included))
            records[child].extend([f"1 FAMC {family}", "2 PEDI birth"])
            families.append(lines)

    if families:
        warnings.append("Some importers display birth parents as a couple. Marriage is never asserted.")
    out = ["0 HEAD", "1 SOUR LOCAL_LINEAGE", "1 SUBM @U1@", "1 GEDC",
           "2 VERS 5.5.1", "2 FORM LINEAGE-LINKED", "1 CHAR UTF-8",
           "0 @U1@ SUBM", "1 NAME Private researcher"]
    for person, lines in records.items():
        out.extend(lines)
        out.extend(spouse_links[person])
    for lines in families:
        out.extend(lines)
    for sid, ref in sources.items():
        source = case["sources"][sid]
        title = source["citation"]
        if len(_text(source["locator"]).encode()) > 246:
            title += ", " + source["locator"]
        title += f" {source.get('url') or ''} (accessed {source['accessed']})"
        out.append(f"0 {ref} SOUR")
        out.extend(_title(title))
    out.append("0 TRLR")
    return "\n".join(out) + "\n", warnings
