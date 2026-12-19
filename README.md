# AirsoftDrop CA

A Canadian airsoft gun, optic, magazine, upgrade part, and tactical gear deal aggregator with multi-facet filtering, cross-retailer price matching, side-by-side comparison, saved loadout totals, and automated daily CAD feed refreshes.

## Project Structure

- `index.html` — Responsive dark-tactical storefront & filter interface (Vanilla HTML/CSS/JS, zero build step)
- `styles.css` — Dark charcoal/slate stylesheet with ranger green & tactical amber accents (mobile drawer, card grid with studio-staged product photos, compact table, compare & loadout modals)
- `app.js` — Client-side search, airsoft faceted filtering (power source, platform, playstyle, finish, complete guns, MOSFET/ETU, full metal), FPS ↔ Joules (0.20g) unit toggle, cross-store matching, sorting, and saved loadout (`localStorage`)
- `data/deals.json` — Normalized CAD deal catalog + retailer metadata across 17 automated Canadian airsoft retailers (Trigger Airsoft, BlackBlitz Airsoft, Gear Up Airsoft, Taktik Airsoft, Spades Tactical, 007 Airsoft, Airsoft Depot, Andy's Airsoft, Toronto Airsoft, DSG Airsoft, Niagara Quartermaster, Maple Airsoft Supply, District Airsoft, DMZ Canada, Airsoft Assault, Replica Airguns, and Airsoft Parts Canada), plus metadata & CSV import support for Canadian Tire and Bass Pro Shops Canada
- `scripts/fetch_deals.py` — Zero-dependency Python 3 updater fetching public Shopify JSON endpoints, WooCommerce Store API v1, OpenCart specials, osCommerce specials, Shift4Shop sales, Zen Cart specials, Replica Airguns airsoft catalogs, and optional affiliate CSV feeds (`--csv`)
- `scripts/sources.json` — Retailer feed URLs, shipping/return metadata, Canadian brands, global exclusion rules (filtering out non-airsoft 4.5mm steel BB/pellet guns, paintball/riot balls, gel blasters, gift cards, and event tickets), and affiliate link templates

## Run Locally

Serve the folder with any static file server (required so `fetch('data/deals.json')` works):

```bash
python3 -m http.server 8080
```

## Refresh Deals

Fetch live automated feeds from all 17 automated Canadian airsoft retailers:

```bash
python3 scripts/fetch_deals.py
```

Import an affiliate CSV export (e.g. for **Canadian Tire** via Impact/CJ or **Bass Pro Shops Canada** via Impact — both restrict direct automated scraping):

```bash
python3 scripts/fetch_deals.py --skip-shopify --skip-woocommerce --skip-opencart --skip-oscommerce --skip-shift4shop --skip-zencart --skip-replicaairguns --keep-existing --csv impact-export.csv
```

## Deployment (Cloudflare Pages + GitHub Actions)

- Hosted as a static site on **Cloudflare Pages** (build output directory: `.`, zero build step).
- `.github/workflows/refresh-deals.yml` refreshes `data/deals.json` daily at 13:00 UTC (5:00 AM PT / 8:00 AM ET) and can also be triggered manually via **Actions → Run workflow**.
