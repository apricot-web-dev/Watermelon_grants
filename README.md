# Watermelon Grants

## Next.js on Vercel

Use Node 24, run `npm ci` then `npm run dev`. The App Router serves the matcher at / and the Node server handles POST /api/match. Run `npm test` and `npm run build` to validate. Local builds use the included exports unless DATABASE_URL or POSTGRES_URL is set.

On Vercel, use the repository root and Next.js preset. Connect Neon through the server-only DATABASE_URL. The build prepares tagged opportunities from CSV and JSON. After compilation the seed script imports a versioned catalog into watermelon_matches_v1 and verifies its row count. Use the table owner connection. Previous versions remain available for rollbacks. For manual imports use `npm run seed` with DATABASE_URL in the shell. Project submissions are processed in memory. The matcher does not store them.

The daily desktop automation and raw SQLite archive remain local. To refresh hosted results, commit updated research-directory.csv, palestine-review.csv, wider-funding-history.csv, causes.tsv, fellowships.json and related.json as applicable and redeploy.

## Local Python edition

The matcher runs from a fresh clone with Python 3.9+ and the included CSV and HTML snapshots. The large SQLite database, raw downloads, local research caches and device-specific daily automation are excluded. Rebuilding the research data requires the source imports below. Run `python3 wider.py` after importing the history and before regenerating the matcher with `python3 fellowships.py`.

Double-click [Start Matcher.command](Start%20Matcher.command) on Mac or run `python3 match.py --open`. Keep the terminal open while using [the local project matcher](http://127.0.0.1:8765/). Paste a public website or enter a description. The reader uses public HTML, skips JavaScript, and prioritizes the first 1,600 characters. Adjust topics and check source links before applying. The matcher reads research-directory.csv and palestine-review.csv on each search.

Open the [funder research desk](funders.html) to filter by application route, check source links and see upcoming deadlines. The [daily research guide](FUNDERS.md) explains how the queue and verification work.

Open [explore.html](explore.html) locally. The cause table covers the database. The tabs are searchable review lists, with two intersecting cause filters, a connection filter and text search. The full dataset lives in watermelon.sqlite. Keep EIN fields as text when importing CSV files.

## Start with Palestine

* Read [matching rules](matching.md), [the phrase dictionary](causes.tsv) and the [organization aliases](recipients.tsv). Cause tags are additive. They do not establish support, eligibility or availability.
* [US awards](palestine-review.csv) includes direct matches, context and likely place-name collisions. [US reporting organizations](palestine-filers.csv) summarizes direct references. Intermediaries and fiscal sponsors can appear. [Founder examples](founder-examples.csv) narrows this to a handful of project names.
* [UK awards](uk-palestine.csv) comes from ten [360Giving publishers](uk-sources.json). See the [360Giving directory](https://grantnav.threesixtygiving.org/datasets/) for licensing. Each row identifies the source, publisher and CC BY 4.0 licence. Fields were normalized, selected and tagged. Amounts stay in the original currency.
* [Federal Palestine mentions](palestine-notices.csv) covers all dates and includes exclusions. [Current federal candidates](federal-review.csv) and [adjacent opportunities](adjacent-current.csv) use the snapshot date. Verify status and restrictions on the original site.
* [Coverage](cause-coverage.csv) counts each record once for each matching tag. The direct Palestine column includes only direct US matches. In [counts](counts.json), multi overlaps the other categories.

## Query all records

Use Python 3.9+ with SQLite 3.33+, curl and Info-ZIP unzip built with USE_DEFLATE64. No subscription or API credentials are needed.

```sh
python3 filter.py palestine digital-rights --status direct
python3 filter.py palestine advocacy --mode uk
python3 filter.py --mode current --status adjacent
python3 filter.py palestine --mode notices --status restriction-review
python3 filter.py climate research --limit 500
python3 search.py 'digital rights' --mode funders
python3 search.py 993441367 --mode awards
python3 search.py 237825575 --mode peers --limit 10
python3 -m unittest
node verify_dashboard.js
```

Tables include award_tags keyed by filing and line, notice_tags keyed by notice id, uk_awards and causes. Use the tagged_history and tagged_notices views, or award_causes and notice_causes for one row per tag. Each bit of mask is a cause. A zero mask means unclassified. For UK awards join causes on (uk_awards.mask & causes.bit) != 0. Multi-tag SQL example follows.

```sql
SELECT name,recipient,purpose,cash,noncash,period,evidence
FROM tagged_history
WHERE mask & (SELECT bit FROM causes WHERE tag='palestine')
AND mask & (SELECT bit FROM causes WHERE tag='education')
AND relevance='direct' LIMIT 50;
```

## Refresh and extend

Run from this directory with network access. Use one refresh at a time. No scheduled job was installed.

```sh
./refresh.sh 2026
# Full US release range on a new machine
./refresh.sh 2019 2020 2021 2022 2023 2024 2025 2026
```

The current snapshot retains roughly 29 GB of downloads and staging data plus the local database. Large archives resume with HTTP ranges. Valid ZIPs are cached by filename. Existing UK and sector files are cached locally. New releases at the same URL need a deliberate cache refresh and previously imported IRS files require rebuilding to replace them. Failed IRS batches roll back individually. Check archive counts and import logs before publishing. The experimental drain, large and stream_year scripts were used to overlap initial downloads with processing. They are unnecessary for routine refresh.

The stage importer tags payments in isolated archive databases and merges the newest filings transactionally. Federal extracts replace the previous snapshot. uk.py keeps the most recent imported row per 360Giving identifier. report.py adds recipient-level evidence and generates the HTML and CSVs. summarize_funders.py groups direct US matches. The monitor checks watch.json and stores source fingerprints and links in data/sources.sqlite. It observes robots exclusions. These are leads, not verified calls.

Append new causes at the bottom of causes.tsv to keep bit assignments stable. After changing vocabulary, rerun python3 tags.py, python3 uk.py, python3 report.py and python3 summarize_funders.py. Do not reorder or remove keys. Quarterly alias and keyword review is advisable.

## Limitations

* [IRS archives](https://www.irs.gov/charities-non-profits/form-990-series-downloads) cover available releases published 2019–2026. Tax periods vary. The imports table records XML counts. A row is a named business recipient with positive cash or noncash support on Form 990 Schedule I or a paid 990-PF entry. Excludes future approvals, individual-only entries and Schedule F. Aggregates, installments and pass-through funds mean records need not be unique grants. The latest ReturnTs and then member filename wins per filing EIN, period end and form among parsed filings. A later amendment without a relevant schedule may be missed. Some ZIP64 archives emit a trailing Info-ZIP directory warning. Member length and CRC are independently checked.
* Matching uses the available names, grant descriptions, stated purposes, funders, eligibility text and selected EINs. This can miss implicit connections and truncated names. A sponsor’s EIN may cover several projects. Ambiguous signs, unrelated towns and restrictions are deliberately kept for review. No political position is inferred. For otherwise unspecific US rows, the [IRS organization file](https://www.irs.gov/charities-non-profits/exempt-organizations-business-master-file-extract-eo-bmf) supplies a broad recipient sector via exact EIN. This proxy can differ from the award purpose and is labeled Recipient NTEE. NTEE mappings are in sectors.py.
* [Grants.gov](https://www.grants.gov/xml-extract) date checks require a grant instrument, a posted date and a current closing and archive window. Forecasts and missing deadlines are excluded. Tags do not check applicant restrictions or cancellations. The separate federal restriction flag is a heuristic.
* Cross-source data has no global award identifier. Compare with [Kindora](https://www.kindora.co/en/llm-info) by volume only. This research snapshot has not been cleared for commercial redistribution.

## Funder research

Open research.html to see the dated source reviews, founder queue or entire directory. Run these commands in order after refreshing the award directory.

    python3 profiles.py
    python3 research_sites.py
    python3 research.py

profiles.py extracts the newest available filing in this local corpus per EIN. It may differ from the most recent filing with a Palestine mention. The preselection box is a historical indication. A donor-advised fund indicator on Form 990 does not identify which payment was donor-directed. Shared websites may represent several foundations.

research_sites.py uses the filing domain or a URL in submission instructions. It fetches robots.txt and up to three public HTML pages per host, caches results for seven days, and does not submit forms. It does not discover missing domains, read PDFs or guarantee website identity. Inspect data/domains for page-level excerpts and errors. research.py joins those signals with the dated official source checks in reviewed.json. The December 31, 2026 reviews remain snapshots until rechecked. The queue retains reviewed priorities 0 and 1 plus website and filing leads with a matching founder topic. It is an initial ranking, not a comprehensive eligibility assessment. No refresh runs automatically.
