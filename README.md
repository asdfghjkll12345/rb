# Ebike Price Tracker
- `python scraper.py` — fetches prices, updates `data/products.json` (current) and `data/changes.json` (change log).
- View locally: `python -m http.server` → http://localhost:8000
- Automate free: push to GitHub, enable Pages (branch root). `.github/workflows/track.yml` runs daily and commits data.
- First run sets the baseline; changes are logged from the second run on.
- Edit `SITES`, `MIN_PRICE`, `SKIP_WORDS` in scraper.py to tune which products count as ebikes.
