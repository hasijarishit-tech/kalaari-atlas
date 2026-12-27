# Kalaari atlas

Unofficial, searchable index of public information about Kalaari Capital. Not affiliated with the firm. It stores titles, links and short excerpts, never full articles.

- `index.html`, `app.js`, `style.css`: the site, with no build step
- `data/`: one JSON file per source
- `scripts/refresh.py`: collector, Python standard library only. Hourly for feeds; `--full` also crawls kalaari.com
- `.github/workflows/refresh.yml`: runs the collector on an hourly schedule (GitHub often delays or skips slots, so expect every few hours), with a full crawl when the last one is over 23 hours old

Instagram and LinkedIn posts are a manual snapshot. Kalaari's KStack perk pages are left out on purpose.
