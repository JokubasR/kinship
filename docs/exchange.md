# Export a private tree

Run `python3 family.py gedcom` from the project directory. Read the warnings, then inspect `private/tree.ged` in a text editor. **Keep the file confidential.** Even a deceased person's citation, URL or place can identify living people. Do not upload it to an online validator.

The export is a one-way snapshot. Preserve the case and original records for future review. Import the file into a fresh local tree first. Compare names, parent links, event dates and citations before using the import elsewhere.

| What the case contains | What goes into GEDCOM |
|---|---|
| People marked deceased with a currently accepted name | One individual each. Accepted names retain their order and spelling, without guessing a surname. Some readers may treat the whole name as given names. |
| Accepted births and deaths | Event, date and place. Year and month precision are preserved. ISO dates are interpreted as Gregorian. Other dates appear as parenthesized phrases. An event with no usable details gets a presence flag. |
| Accepted birth mother or birth father links | One family record per child with eligible parents. GEDCOM uses `WIFE` and `HUSB` for these roles. The file asserts no marriage, partnership or separate sex fact. Some readers display co-parents as spouses or repeat a family for each child. |
| Supporting citations for the above | Source title, URL if supplied, access date and page or locator. A long locator moves into the title. Parentage citations attach to the child's family record. Review the case to see which citation supports each parent. |

Other relationships, other events, living or unknown-status people, ambiguous parent roles, unaccepted claims, contrary or contextual evidence, quotations, notes, labels and attachments stay in the case. The exporter omits unsafe names and overlong date or place fields with a warning. Without eligible people the file contains only a header, generic submitter and trailer.

The format targets the [GEDCOM 5.5.1 lineage-linked grammar with errata](https://gedcom.io/specifications/ged551-with-inline-errata.html), especially pages 23–28 and 31–40, in UTF-8. `LOCAL_LINEAGE` is a local producer identifier. The tests cover this subset and do not certify compatibility with every importer.
