# Family places

Open `examples/map.html` locally. Select the numbered marker to separate the two nearby places. Choose **Brindlewake Quay** and expand a citation to open the corresponding source in the notebook. Switch to **World** to find the overseas letter. All example families and event locations are invented.

## Map a case

1. Run `python3 family.py init` for a new case or `python3 family.py next` to resume. Review the [event and its evidence](ledger.md). The CLI lists claim IDs with a place but no coordinates.
2. Run `python3 family.py snapshot`. Add justified coordinates to `private/places.json`. Keep the original place spelling in the claim. Use a public place reference only when authorized. Never send a family record or address to a geocoder.
3. Run `python3 family.py check` and `python3 family.py report`. Open **Map** in `private/index.html`. To regenerate just `private/map.html`, use `python3 family.py map`.

The map works offline. Opening an external source link contacts that provider. The HTML embeds locations, people, event details and citations even when filtered. Keep it private.

## Place file

The fictional example below maps the three birth claims with the exact place `Brindlewake Quay`. The optional override for `C13` illustrates a doubtful location. See [the full example](../examples/places.json) and [the fictional ledger](../examples/case.json).

```json
{
  "focus": "P1",
  "places": {
    "Brindlewake Quay": {
      "lat": 55.4,
      "lon": 23.7,
      "precision": "locality",
      "region": "Brindlewake ward",
      "note": "Invented town marker. The register gives no house coordinates."
    }
  },
  "events": {
    "C13": {"candidate": true, "detail": "Check the historical ward boundary."}
  }
}
```

- **Places.** Supply decimal latitude and longitude and one precision level, `site`, `locality`, `parish` or `region`. Use `note` and optional `url` for the coordinate source, uncertainty and date. A parish centre cannot establish the exact residence. Never invent coordinates. Unknown places can stay unmapped.
- **Namesakes.** Use distinct keys for different settlements. Set an optional `name` for display, then assign a claim with `"events": {"C13": {"place": "Quay East", "candidate": true}}`. Choose one working point per claim and keep alternatives in the ledger. Document the reason when the mapped key differs from the original text.
- **Events.** Birth, death, residence and other event claims match place keys exactly. An explicit `events` entry can also locate a different claim. The map skips rejected claims. Non-accepted claims and any place or event flagged `candidate` use broken rings. Switching off **Include leads** hides them. A reviewed claim can still have an uncertain location.
- **Generations.** The focus defaults to the first person. Accepted birth-parent links determine the paternal or maternal side and shortest generation distance. Shared ancestors can appear on both sides. For a documented special case, supply `side` (`father`, `mother`, `both`, `other`) or `distance` (0 for the focus, 1 for a parent, 2 for a grandparent) in the event override. Explain it in `detail`. Display overrides never create family links or approvals.

The Lithuania view covers the surrounding rectangle. **World** includes every mapped point. The [modern basemap](basemap.md) provides orientation. Check the historical jurisdiction separately, especially when villages share a name.
