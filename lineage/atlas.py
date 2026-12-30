"""Project a validated ledger onto manually identified places, entirely offline."""
import re
from collections import defaultdict, deque
from urllib.parse import urlsplit

from .ledger import choices, fields, require, string


def _validate(config, case):
    fields(config, "Map", "", "focus", "places events")
    require("focus" not in config or config["focus"] in case["people"], "Unknown map focus")
    places = config.get("places")
    events = config.get("events", {})
    require(isinstance(places, dict), "Map needs a places object")
    require(isinstance(events, dict), "Map events must be an object")
    for key, place in places.items():
        require(string(key), "Each place needs a name")
        fields(place, key, "precision", "name region note url", "lat lon candidate")
        choices(place, key, precision="site locality parish region")
        for field, limit in (("lat", 90), ("lon", 180)):
            value = place.get(field)
            require(type(value) in (int, float) and -limit <= value <= limit,
                    f"{key} invalid {field}")
        require(isinstance(place.get("candidate", False), bool), f"{key} invalid candidate")
        if "url" in place:
            url = place["url"]
            link = urlsplit(url)
            require(link.scheme in ("https", "http") and link.hostname and link.username is None
                    and not re.search(r"[\\\s\x00-\x1f\x7f]", url) and link.port != 0,
                    f"{key} invalid place URL")
    for cid, event in events.items():
        require(cid in case["claims"], f"{cid} unknown map claim")
        fields(event, cid, "", "place side detail", "distance candidate")
        require("place" not in event or event["place"] in places, f"{cid} unknown map place")
        if "side" in event:
            choices(event, cid, side="father mother both other")
        distance = event.get("distance", 0)
        require(type(distance) is int and distance >= 0, f"{cid} invalid distance")
        require(isinstance(event.get("candidate", False), bool), f"{cid} invalid candidate")


def _ancestors(claims, states, focus):
    parents = defaultdict(list)
    for cid, claim in claims.items():
        if (states[cid] == "accepted" and claim["type"] == "parent"
                and claim["role"] in ("birth father", "birth mother")):
            parents[claim["person"]].append((claim["target"], claim["role"].split()[1]))

    # Breadth first, keeping the shortest path on each side for shared ancestors.
    paths = defaultdict(dict)
    queue = deque([(focus, "other", 0)])
    while queue:
        pid, side, distance = queue.popleft()
        if side in paths[pid]:
            continue
        paths[pid][side] = distance
        for parent, role in parents[pid]:
            queue.append((parent, role if pid == focus else side, distance + 1))
    return {pid: ("both" if len(sides) > 1 else next(iter(sides)), min(sides.values()))
            for pid, sides in paths.items()}


def _source(row, sources):
    source = sources[row["source"]]
    return dict(id=row["source"], bearing=row["bearing"],
                **{k: source[k] for k in ("citation", "locator", "url") if k in source})


def build(case, states, config):
    """Keep place uncertainty separate from the ledger's human review state."""
    _validate(config, case)
    people, claims = case["people"], case["claims"]
    focus = config.get("focus", next(iter(people), None))
    paths = _ancestors(claims, states, focus)
    overrides = config.get("events", {})
    mapped, unmapped = {}, []
    for cid, claim in claims.items():
        kind = claim["type"]
        if states[cid] == "rejected":
            continue
        if cid not in overrides and (kind not in ("birth", "death", "residence", "event")
                                     or "place" not in claim):
            continue
        event = overrides.get(cid, {})
        key = event.get("place", claim.get("place"))
        if key not in config["places"]:
            unmapped.append(cid)
            continue
        place = config["places"][key]
        if key not in mapped:
            mapped[key] = dict(name=place.get("name", key), region=place.get("region", ""),
                               note=place.get("note", ""), events=[],
                               **{k: place[k] for k in ("lat", "lon", "precision", "url") if k in place})
        pid = claim["person"]
        side, distance = paths.get(pid, ("other", None))
        date = claim.get("date", "")
        year = date[:4] if re.fullmatch(r"[0-9]{4}(-[0-9]{2}){0,2}", date) else date
        candidate = states[cid] != "accepted" or place.get("candidate", False) or event.get("candidate", False)
        mapped[key]["events"].append(dict(
            claim=cid, person=people[pid]["label"], pid=pid, year=year,
            kind=claim["value"] if kind == "event" else kind,
            side=event.get("side", side), distance=event.get("distance", distance),
            state=states[cid], candidate=candidate, detail=event.get("detail", ""),
            sources=[_source(row, case["sources"]) for row in claim["evidence"]],
        ))
    return dict(focus=people[focus]["label"] if focus else "", places=list(mapped.values()), unmapped=unmapped)
