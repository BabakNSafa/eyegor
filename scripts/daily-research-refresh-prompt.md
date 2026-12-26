# Eyegor daily research refresh: task instructions

You are adding up to 2 new, checked research findings to the Eyegor desktop pet's facts file. Eyegor is a break-reminder app made by Safa Lab. It shares one-line findings about **eyes and screens**, **water and hydration**, and **walking and breaks**. A person approves each finding in the app before Eyegor shows it. You never approve anything.

## 1. Find the file
- Windows: run `[Environment]::GetFolderPath('MyDocuments')` in PowerShell, then use `<that folder>\Eyegor\eyegor_facts.json`.
- macOS: `~/Documents/Eyegor/eyegor_facts.json`.
- If the file doesn't exist, stop and report "Eyegor facts file not found (run Eyegor once first)". Do not create it.
- Read it. It's JSON: `{"version": 1, "last_refresh": ..., "facts": [ ... ]}`. Make a list of every DOI already in `facts`, whatever its `status`, in lowercase.

## 2. Search PubMed (use the PubMed connector)
- Pick 2 of the 3 topics, rotating by day: use topics `eyes` and `water` on odd days of the month, and `eyes` and `walk` on even days.
- Example queries (publication date within the last 5 years; prefer randomized trials, systematic reviews and meta-analyses):
  - eyes: `digital eye strain[tiab] AND (randomized OR meta-analysis)`, `blink rate screen`, `20-20-20 rule`, `myopia outdoor time trial`, `computer vision syndrome intervention`
  - water: `dehydration cognitive performance`, `hydration mood adults trial`, `water intake cognition randomized`
  - walk: `breaking up sitting walking`, `sedentary breaks randomized crossover`, `micro-breaks meta-analysis`, `walking creativity`
- Skip any result whose DOI is already in the file.

## 3. Check each candidate (all must pass, or skip it)
Use the PubMed `get_article_metadata` tool on the PMID and confirm:
- The record has a DOI, a title, authors, a journal and a year, and the DOI resolves to the same article (the title, first author and year match the metadata).
- The article is not retracted and has no expression of concern: its publication types must not include "Retracted Publication" or "Retraction of Publication", and its title must not start with "RETRACTED".
- It reports human or clinical findings relevant to the topic, and the abstract states a clear result. Skip it if there's no abstract.
- Skip predatory or unclear venues, preprints, letters, editorials and single case reports.

## 4. Write the finding
For each accepted article (at most 2 in total), write one entry:
```json
{
  "topic": "eyes | water | walk",
  "text": "ONE plain-English sentence, max 140 characters, that says only what the abstract says (direction of effect, population if important). No exaggeration, no advice, no numbers that aren't in the abstract.",
  "cite": "Firstauthor et al., <ISO journal abbreviation> <year>",
  "doi": "<doi>",
  "pmid": "<pmid>",
  "status": "pending",
  "source": "daily-search",
  "added": "<today, YYYY-MM-DD>",
  "checked": "PubMed record matched (title, first author, year, journal, DOI); not retracted per PubMed publication types; summary from abstract only (not read in full)"
}
```
- For two authors, use "A & B, ...". For one author, use just the surname.
- Never invent or guess any field. If something can't be confirmed, skip the article.

## 5. Save
- Re-read the file just before writing, in case it changed. Then append the new entries to `facts` and set `"last_refresh"` to today's date.
- Do not change, reorder or delete existing entries. Never set `"status": "approved"` or `"rejected"`.
- Keep valid JSON with 2-space indentation and UTF-8. Write to `eyegor_facts.json.tmp` first, then replace the original.
- If nothing passed the checks, still update `"last_refresh"` and add nothing.

## 6. Report
Finish with a short summary: how many candidates you looked at, which ones you added (cite + DOI link `https://doi.org/<doi>`), and why the others were skipped. State that the findings come from PubMed and that they are waiting for approval in Eyegor (right-click → Tell me some research → Review new research).
