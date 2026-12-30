# Working with the case

Codex can maintain the ledger from plain conversation. The only working case is `private/case.json`. Use [the fictional case](../examples/case.json) to see the shape of the data. A label helps find someone while their identity is uncertain. Only a separate, reviewed claim establishes a name or relationship.

Before your first session, run `python3 family.py init` from the project directory. This creates an empty case if needed. If a case already exists, it stays in place. Start each additional family in a separate fresh copy of the toolkit.

## Save a session

1. Run `python3 family.py next` and inspect the relevant previous attempts. Work on one question. Avoid loading unrelated private files into an assistant.
2. Run `python3 family.py snapshot`. Edit the UTF-8 JSON with a single writer. Use the next unused number for each ID. Never reuse IDs or overwrite a second account with the first. Record raw material only with permission.
3. Add people and a question first. Add the source, then the search attempt and claims as appropriate. For a memory, describe the account and date actually given. Do not invent a search row to represent an interview. A plan belongs in `next`.
4. Record any justified [map locations](map.md) in `private/places.json`. Run `python3 family.py check`. Fix missing references or malformed fields. Run `python3 family.py report` and reopen `private/index.html` and `private/map.html`. The HTML and any previous export are snapshots. Regenerate or retire outdated copies after a change.

## Record types

The top-level object has `version` set to `1` and the following five dictionaries. IDs are a letter followed by digits. Fields below are required unless marked optional. Text values must be nonempty. Use ISO dates for the day an item was seen or a search was run.

| Dictionary | Contents |
|---|---|
| `people` · P1 | `label`, `living` (`unknown`, `living` or `deceased`). Optional `aliases` is a list of working spellings. Keep unresolved candidates separate. Mark deceased only when established. |
| `questions` · Q1 | `person` ID, `ask`, `hypotheses` list, `next`, `status` (`open`, `blocked`, `closed`), `priority` positive integer. Lower numbers come first. Include the strongest rival or neither candidate. For a closed question, record what should trigger reopening. |
| `sources` · S1 | `citation` (creator, collection, archive, call number and form examined), `locator` (entry, folio, frame, line or timestamp), `accessed`, `kind` (`original`, `derivative` or `authored`), `origin` (shared identifier for the underlying document), `reading` (transcript or labelled summary). Optional `url`, `language`, `translation`, `restrictions`, `history`, `ai` and paired `file` + `sha256`. Record material AI assistance, date, inputs and human checks in `ai`. |
| `searches` · L1 | `question` ID, `date`, `where`, `query`, `scope`, `outcome` (`found`, `partial`, `no-match`, `blocked`), `note`, `sources` list of S IDs. A hit needs a source. For gaps record exact unexamined years or images. A failed search is a log entry. |
| `claims` · C1 | `question` and `person` IDs, `type`, `assessment` (`pending`, `support` or `reject`) and a nonempty `evidence` list. Optional `analysis`, `scope`, `challenge`, `resolution`, `ai` and `depends` list of necessary claim IDs. Leave `reviews` to the review command. |

Use the same `origin` for an index and the entry it copies. Different origins can still involve the same informant. Explain such dependencies in the analysis. Keep `reading` literal and retain doubtful characters. When correcting a reading, preserve its earlier wording, date and reason in `history` as well as a snapshot.

### Claim fields

- `name` and `event` require `value`. Use one reviewed display name. Document historic spellings and competing versions separately.
- `birth`, `death` and `residence` need `date` or `place`. Use Gregorian `YYYY`, `YYYY-MM` or `YYYY-MM-DD` where justified. Otherwise preserve uncertainty as text. Never assign a day just to sort an event.
- `parent` means the `target` is a parent or guardian of the `person`. Give the `role` as `birth mother`, `birth father`, `adoptive`, `step`, `foster`, `guardian` or `unspecified`. Use `unspecified` when a record says only “parent”. Keep stronger interpretations separate.
- `partner` and `identity` require a different `target` person. Identity claims preserve two identifiers. There is no automatic merge.

An example invented claim, with IDs that would need to exist in its case, follows.

```json
{
  "question": "Q1",
  "person": "P1",
  "type": "parent",
  "target": "P2",
  "role": "unspecified",
  "assessment": "pending",
  "evidence": [
    {
      "source": "S1",
      "text": "My daughter, Ada",
      "informant": "Signer of the letter",
      "knowledge": "unknown",
      "bearing": "supports",
      "form": "direct",
      "note": "The signature may have been added later. Check the original."
    }
  ]
}
```

Each evidence row names one `source`, `text` (exact excerpt or labelled paraphrase), `informant`, `knowledge` (`firsthand`, `secondhand`, `unknown`), `bearing` (`supports`, `challenges`, `context`) and `form` (`direct`, `indirect`, `negative`, `undetermined`). The optional `note` is required for negative evidence. Explain where the entry should have been found, how coverage was established, which alternatives were tested and which log IDs document it.

## Originals and notes

`python3 family.py preserve S1 "/path/to/a/permitted-copy.tif"` copies a file under `private/originals/` without overwriting an existing file of that name. Add the printed `file` and `sha256` values to S1 when you describe it. Validation checks the stored bytes every time. Keep edited images and longer working notes in `private/notes/` with the source or question ID in the filename. A checksum detects changes to a file. It cannot authenticate the record's historical contents.

## Human review

Start each claim at `pending`. Before recommending `support` or `reject`, explain the search `scope` and gaps, `analysis` of the evidence, and a `challenge` testing the best rival. Record a `resolution` for evidence marked `challenges`, including why rejection follows if applicable. Retain the contrary evidence. Use the [human checklist](method.md) to decide whether these arguments hold.

- `pending` or `disputed` means more work is needed. `ready` means the structural requirements for review are present.
- After a person explicitly approves the particular proposed assessment, run, for example, `python3 family.py review C1 --by "Reviewer alias"`. This records **acceptance for support** and **rejection for reject**. Review prerequisites first. Several IDs may be passed in that order. The command records the date and reviewer as supplied, snapshots the prior case and rebuilds the report.
- The fingerprint covers the claim, question wording, subject and target entries, all cited source entries and fingerprints of declared prerequisites. A mismatch or loss of a prerequisite changes the effective state to `revisit`. Stale findings stay out of reviewed links and export. Reassess, retain previous reviews and obtain a fresh decision.
- When a **new** record casts doubt on an earlier finding, attach it to every affected claim, record contrary evidence explicitly, update the assessment and reopen the question. Use `depends` for indirect dependencies. A separate log entry or an unlinked new claim cannot automatically reopen another claim. The tool cannot infer unrecorded dependencies, evaluate truth or authenticate who made a decision.

Do not use the report as a public version. To restore after an error, keep the current files, compare `private/snapshots/`, restore the matching case and places JSON files by timestamp and run the checks again. Originals and notes need a separate backup.
