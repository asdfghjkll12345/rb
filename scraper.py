#!/usr/bin/env python3
"""Fetch ebike prices (Shopify or WooCommerce storefronts) and log price changes."""
import json, sys, time, datetime as dt, urllib.request
from pathlib import Path

SITES = {
    "Aventon": "https://www.aventon.com/en-ca",
    "Rad Power Bikes": "https://radpowerbikes.ca",
    "Biktrix": "https://www.biktrix.ca",
    "Voltbike": "https://voltbike.com",
    "Envo Drive": "https://envodrive.com",
}
MIN_PRICE = 600  # CAD; filters out accessories
SKIP_WORDS = {"battery", "charger", "helmet", "lock", "rack", "fender", "fenders", "light",
              "lights", "bag", "basket", "tire", "tires", "gift", "card", "kit", "part",
              "parts", "accessory", "accessories", "warranty", "trailer", "seat", "pedal", "pedals"}
DATA = Path(__file__).parent / "data"
UA = {"User-Agent": "Mozilla/5.0 (price-tracker; personal use)"}

def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)

def shopify(base):
    out = []
    for page in range(1, 21):
        prods = get(f"{base}/products.json?limit=250&page={page}").get("products", [])
        if not prods:
            break
        for p in prods:
            prices = [float(v["price"]) for v in p["variants"] if v.get("price")]
            if not prices:
                continue
            comp = [float(v["compare_at_price"]) for v in p["variants"] if v.get("compare_at_price")]
            out.append(dict(id=str(p["id"]), name=p["title"], url=f"{base}/products/{p['handle']}",
                            price=min(prices), compare_at=max(comp) if comp else None))
    return out

def woo(base):
    out = []
    for page in range(1, 21):
        prods = get(f"{base}/wp-json/wc/store/v1/products?per_page=100&page={page}")
        if not prods:
            break
        for p in prods:
            pr = p["prices"]; d = 10 ** int(pr.get("currency_minor_unit", 2))
            reg = float(pr["regular_price"]) / d
            out.append(dict(id=str(p["id"]), name=p["name"], url=p["permalink"],
                            price=float(pr["price"]) / d, compare_at=reg if reg > float(pr["price"]) / d else None))
    return out

def fetch_site(base):
    base = base.rstrip("/")
    try:
        return shopify(base)
    except Exception as e:
        print(f"  shopify failed ({e}); trying WooCommerce", file=sys.stderr)
        return woo(base)

def is_bike(p):
    words = set(p["name"].lower().replace("-", " ").split())
    return p["price"] >= MIN_PRICE and not (words & SKIP_WORDS)

def main():
    state = json.loads((DATA / "products.json").read_text())
    changes = json.loads((DATA / "changes.json").read_text())
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    ok = 0
    for site, base in SITES.items():
        print(f"{site}…")
        try:
            items = [p for p in fetch_site(base) if is_bike(p)]
        except Exception as e:
            print(f"  FAILED: {e}", file=sys.stderr); continue
        ok += 1
        for p in items:
            key = f"{site}:{p['id']}"
            old = state.get(key)
            if old and abs(old["price"] - p["price"]) > 0.004:
                delta = round(p["price"] - old["price"], 2)
                changes.append(dict(date=now, site=site, name=p["name"], url=p["url"],
                                    previous_price=old["price"], new_price=p["price"],
                                    change=delta, change_pct=round(delta / old["price"] * 100, 2)))
                print(f"  CHANGE {p['name']}: {old['price']} -> {p['price']}")
            state[key] = dict(site=site, name=p["name"], url=p["url"], price=p["price"],
                              compare_at=p["compare_at"], first_seen=(old or {}).get("first_seen", now),
                              last_seen=now, last_changed=now if (not old or abs(old["price"]-p["price"])>0.004) and old else (old or {}).get("last_changed"))
        time.sleep(1)
    (DATA / "products.json").write_text(json.dumps(state, indent=1))
    (DATA / "changes.json").write_text(json.dumps(changes, indent=1))
    (DATA / "meta.json").write_text(json.dumps({"last_run": now}))
    sys.exit(0 if ok else 1)

if __name__ == "__main__":
    main()
