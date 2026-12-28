# Kalaari atlas

Unofficial, searchable index of public information about Kalaari Capital. Not affiliated with the firm. It stores titles, links and short excerpts, never full articles.

- `index.html`, `app.js`, `style.css`: the site, with no build step
- `data/`: one JSON file per source
- `data/vcnews.json`: Indian VC headlines, collected automatically and kept for 120 days
- `data/firms.json`, `data/examples.json`: written by hand on 28 December 2026; edit them directly
- `data/quotes.json`: investor lines and ideas, written by hand on 28 December 2026. Only entries whose `form` starts with "Exact" are verbatim
- `data/briefs.json`, `data/reports.json`: written by hand on 28 December 2026. A brief attaches to any headline that matches its `match` pattern between its `from` and `to` dates
- `scripts/stories.py`: groups headlines into stories and pulls deal facts from Entrackr, Inc42 and Economic Times articles. It stores facts only, never article text
- `scripts/refresh.py`: collector, Python standard library only. Hourly for feeds; `--full` also crawls kalaari.com
- `.github/workflows/refresh.yml`: runs the collector on an hourly schedule (GitHub often delays or skips slots, so expect every few hours), with a full crawl when the last one is over 23 hours old

Instagram and LinkedIn posts are a manual snapshot. Kalaari's KStack perk pages are left out on purpose.
