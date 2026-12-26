# Daily research refresh

Eyegor reads its research findings from a JSON file:

- Windows: `Documents\Eyegor\eyegor_facts.json`
- macOS: `~/Documents/Eyegor/eyegor_facts.json`

On first run, Eyegor writes its built-in findings there. Eyegor checks the file every minute while it runs.

## Search from inside Eyegor

Choose **right-click → Tell me some research → Look for new research now (PubMed)**, for all topics or just one. This needs no Claude account:

- It looks for randomized trials, systematic reviews and meta-analyses from the last 5 years and adds up to 2 new papers per topic. There's nothing to approve.
- It skips papers already in the file, papers PubMed marks as retracted or under an expression of concern, preprints, letters, editorials, case reports and study protocols.
- The title, authors, journal, year and DOI are copied from the PubMed record. Eyegor writes no summary.
- The search matches words in titles, so some results may be off-topic. Choose **Don't show the last one again** and they won't come back.

## How new findings arrive from the daily refresh

This is **optional**. Without it, Eyegor uses the findings it ships with. If you use Claude with a PubMed connector, you can set up a daily scheduled task (for example in the Claude desktop app under *Scheduled*) using the instructions in [`scripts/daily-research-refresh-prompt.md`](../scripts/daily-research-refresh-prompt.md). Each run:

1. It searches PubMed for recent studies on screens and eyes, hydration and cognition, and breaks and walking.
2. It skips any DOI that's already in the file, whatever its status.
3. For each candidate it checks the PubMed record (title, first author, year, journal, DOI) and skips anything marked as retracted.
4. It writes **at most 2** new findings per day as `"status": "pending"`, each with a one-line summary of the abstract, the citation, DOI, PMID and a note of what was checked.
5. It never changes existing entries.

A scheduled task usually only runs while the Claude app is open and the computer is awake. You can also run the same steps by hand whenever you like.

## How Eyegor checks papers

With every search, about once a week, and within a few hours of the daily refresh adding something, Eyegor looks up each paper on PubMed:

- **Retracted:** dropped and never shown again.
- **Corrected (erratum):** PubMed updates its own record when a title or author list is corrected, and Eyegor uses the current record. Correction notices rarely say what else changed, so a corrected paper is shown by its title instead of a one-line summary. The About page lists the correction.
- **Republished or updated**, such as a preprint that is now in a journal: replaced by the new version.
- **Added by the daily refresh:** accepted once the DOI matches PubMed, and shown by the paper's own title instead of the AI-written summary.
- **Not found, or the DOI doesn't match:** not shown, and checked again later.

These checks rely on what PubMed has recorded, so a very recent retraction can take a while to show up.

## File format

```json
{
  "version": 1,
  "last_refresh": "2026-12-27",
  "facts": [
    {
      "topic": "eyes",                  // eyes | water | walk
      "text": "One sentence, under 140 characters, faithful to the abstract.",
      "cite": "Firstauthor et al., Journal Abbrev Year",
      "doi": "10.xxxx/xxxxx",
      "pmid": "12345678",
      "status": "pending",              // pending | approved | rejected | retracted | superseded
      "source": "daily-search",         // or manual-search, or built-in
      "added": "2026-12-27",
      "checked": "PubMed record matched (title, first author, year, journal, DOI); not retracted per PubMed; summary from abstract only"
    }
  ]
}
```

## Running the refresh without the scheduled task

Anyone with Claude and the PubMed connector can run the same steps. The task's full instructions are in [`scripts/daily-research-refresh-prompt.md`](../scripts/daily-research-refresh-prompt.md).
