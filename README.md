# PursePrice

New designer handbags on sale, checked every day: [purseprice.com](https://purseprice.com).

A GitHub Actions job (`.github/workflows/scrape.yml`) reads each store's public product feed, keeps bags marked down from the store's own regular price, records the day's prices, and rebuilds `index.html`, which GitHub Pages serves.

```
python scraper.py            # scrape, update data/, build index.html
python -m stores.dooney      # preview one store; writes nothing
python -m unittest           # tests
```

Stores: Dooney & Bourke and ILoveDooney. See `CLAUDE.md` for the rules and layout.
