# Lithuania · finding the right register

Use this guide when a document or interview points to a Lithuanian locality or a record held in Lithuania. Start with **one event, a date range, a place as written and the community or registry office if known**. The [Lithuanian State Historical Archives (LVIA)](https://lvia.archyvai.lrv.lt/en/faq/) explains why a surname alone rarely locates an entry.

## 1. Identify the place for that year

Copy the spelling and script exactly. Keep each candidate village separate. Compare nearby towns, district, estate, known neighbours and travel distance against the [Lithuanian place-name map](https://www.geoportal.lt/vietovardziai/) and the [LVIA indexes](https://lvia.archyvai.lrv.lt/en/ndexes-of-fonds-and-record-books/). These include town names from the Russian Empire period and a 1959 locality list. A modern map helps locate a village. Verify the historical parish or civil district independently before excluding a candidate.

If only a country is known, first seek a more precise place in a family document, marriage record or migration file. Keep religion unknown unless supported by evidence.

## 2. Choose a record series

| Clue | First route |
|---|---|
| Historical birth, marriage or death | Look up the place in the relevant [LVIA community index](https://lvia.archyvai.lrv.lt/en/ndexes-of-fonds-and-record-books/). Options include Roman Catholic, Jewish, Orthodox, Old Believer and Evangelical Reformed records. There are separate lists for Užnemunė and former Vilnius diocese parishes now in Belarus. Use the all-fonds list for other communities. |
| Event around 1940 | Check both systems. [LVIA's holdings description](https://lvia.archyvai.lrv.lt/lt/apie-mus/saugome/) dates its Catholic register collection to 1599–1941 and its civil registration series from 15 August 1940. Coverage varies by office, parish, year and event. |
| Household in the Vilnius or Kaunas governorate in 1897 | Check the [place index to census fond 768](https://lvia.archyvai.lrv.lt/en/ndexes-of-fonds-and-record-books/) for surviving material. Check the household's stated relationships before inferring kinship. |
| Jewish community | [LitvakSIG](https://www.litvaksig.org/all-lithuania-database/) offers indexed leads across multiple languages. Trace each result to its archival reference. |
| Citizenship, family composition, schooling or military service | Check the [Lithuanian Central State Archives](https://lcva.archyvai.lrv.lt/en/access-and-service/services/) for complementary records. |

## 3. Go from catalogue to image

1. In the [LVIA digitized files list](https://lvia.archyvai.lrv.lt/en/digitization/), filter by a place stem and event. Try `gimimo` (birth), `krikšto` (baptism), `santuokos` (marriage) or `mirties` (death). Compare years and languages. Follow the file link to the [EAIS digital reading room](https://eais.archyvai.lt/repo-ext).
2. If [ePaveldas](https://www.epaveldas.lt/) shows only a cover, open it, expand **Objekto duomenys** and follow **Skaitmeninė skaitykla** ([LVIA instructions](https://lvia.archyvai.lrv.lt/lt/DUK/)). Two portals showing one image supply one source.
3. Check title pages, section boundaries, missing leaves and any handwritten index. For example, [Klovainiai, LVIA f. 1412, ap. 1, b. 31](https://lvia.archyvai.lrv.lt/en/news/updated-list-of-digitized-lithuanian-state-historical-archives-files-r6/) covers births in 1714–1732, but marriages only in 1723–1727 and 1731–1732. A 1729 marriage falls outside those listed sections.
4. If the file title is missing online, browse the scanned inventory. [LVIA explains](https://lvia.archyvai.lrv.lt/lt/naujienos/kaledine-dovana-kuria-galima-ispakuoti-ne-karta-ChG/) why a blank catalogue result can coexist with surviving files. Log the exact years and images checked and flag any unexamined gaps.

**Citation pattern**

LVIA, f. [fondas], ap. [apyrašas], b. [byla], [creator and volume title], l. [leaf and side], entry [number], [event and date as written], [portal and image number], [permanent link], accessed [date].

## 4. Read before linking

Check the page heading and adjacent entries for the language and handwriting. [FamilySearch's Lithuania introduction](https://cms-b-assets.familysearch.org/55/54/8102e7bb48d9a7e3020ee677afdc/599815-introduction-to-lithuanian-genealogy.pdf) covers Latin, Polish, Russian and Lithuanian records. Keep the original text, transliteration, translation and proposed modern spelling separate. Record both dates if two appear. Identify the event and calendar before converting either. Compare the village, parents, spouse, witnesses and godparents with another record. A matching name is a lead.

**Access check.** Consult [LVIA's current restrictions](https://lvia.archyvai.lrv.lt/en/faq/) for recent records and special agreements, particularly fonds 3001–3007. Record restricted items as inaccessible. Keep personal details private and get approval before contacting an archive or ordering a paid search.

## Optional parish index · gimin.es

The [parish catalogue](https://gimin.es/en/parapijos) shows partial coverage. A listed date range can contain unread pages. You can use the catalogue manually or configure the [read-only gimin.es MCP server](https://gimin.es/en/mcp) for Codex. Both send queries to an external service. Keep the case file, living people's details and unrelated family context private.

To opt in, review [the configuration template](../../templates/gimines.toml). Create the `.codex/` directory in this project and copy the template to `.codex/config.toml`. If that file exists, merge only the missing `[mcp_servers.gimines]` section, preserving other settings. Keep the configuration local. In a trusted project, use `codex mcp get gimines` to check the configuration and start a fresh chat if needed. See [Codex MCP setup](https://developers.openai.com/codex/mcp/).

Use [prompts 15 and 16](../../.agents/skills/genealogy-research/references/prompts.md) in separate phases.

1. For **coverage only**, supply the event, years and place to prompt 15. Use `gimines_about`, `gimines_list_parishes` and `gimines_get_parish` to compare each candidate parish with LVIA's inventory. Recheck additions with `gimines_latest_books`. Stop before searching for people.
2. For **a requested historical search**, use prompt 16 with a named deceased person and bounded event, location and years. Search with `gimines_search_records`, then open plausible hits with `gimines_get_record`. Broaden to `gimines_surname_overview` only if a spelling survey is in scope. Log filters, results, record links and gaps. If a scan is inaccessible, keep the match as an index-only lead.

The site's [reliability notes](https://gimin.es/en/patikimumas) describe AI transcription errors, duplicate registers and inferred families. Check names, places and roles against the image. Keep the [archival citation](https://gimin.es/en/saltiniai) alongside the discovery link. Count copies sharing one origin together. If the index misses, browse the relevant register section before drawing conclusions.
