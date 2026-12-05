"""Collect a small sample of public product pages from bathroomspareparts.co.uk.

robots.txt (checked 5 Dec 2026) allows category (-c.asp) and product (-p.asp)
pages and asks for Crawl-delay: 10, so we wait 10 s between every request.
Product facts come only from each page's schema.org Product JSON-LD.

Writes data/raw_products.jsonl as it goes, then data/catalogue.csv.
"""

import csv
import html
import json
import re
import sys
import time
import urllib.request
from pathlib import Path

BASE = "https://www.bathroomspareparts.co.uk/"
UA = "Mozilla/5.0 (compatible; venezia-challenge-sample; 10s crawl delay)"
DELAY = 10.0
ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw_products.jsonl"
CSV_OUT = ROOT / "data" / "catalogue.csv"

# (our category label, site category page, how many products to take)
CATEGORIES = [
    ("Tap cartridges", "adora-cartridges-6172-c.asp", 14),
    ("Tap cartridges", "mira-cartridges-28576-c.asp", 14),
    ("Tap cartridges", "12--34-dx-ceramic-disc-cartridges-15521-c.asp", 12),
    ("Toilet and cistern parts", "geberit-flush-plates-1667-c.asp", 10),
    ("Toilet and cistern parts", "fluidmaster-fill-valves-2223-c.asp", 8),
    ("Toilet and cistern parts", "geberit-flush-valves-2445-c.asp", 8),
    ("Shower parts", "mira-shower-heads-hoses---spares-2201-c.asp", 12),
    ("Shower parts", "euroshowers-shower-hoses-29172-c.asp", 8),
    ("Wastes", "basin-pop-up-wastes-2363-c.asp", 10),
    ("Wastes", "bath-wastes--spares-1722-c.asp", 10),
    ("Seals and washers", "mira-oringsseals-28736-c.asp", 10),
    ("Seals and washers", "bsp-bathshower-seals-2393-c.asp", 10),
]

BOILERPLATE = re.compile(
    r"(We carry a large range|Customer Service & First Class Delivery|"
    r"If you require help with your purchase).*$",
    re.S | re.I,
)
_last = 0.0


def fetch(url: str) -> str:
    global _last
    wait = DELAY - (time.monotonic() - _last)
    if wait > 0:
        time.sleep(wait)
    _last = time.monotonic()
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8", errors="ignore")


def ld_blocks(html: str) -> list[dict]:
    out = []
    for m in re.finditer(
        r'<script type="application/ld\+json">(.*?)</script>', html, re.S
    ):
        try:
            out.append(json.loads(m.group(1)))
        except json.JSONDecodeError:
            pass
    return out


def product_urls(html: str) -> list[str]:
    for block in ld_blocks(html):
        if block.get("@type") == "ItemList":
            return [i["url"] for i in block.get("itemListElement", [])]
    return []


def fits_from_name(name: str, part: str) -> str:
    """'Adora Serene Basin Cartridge (for MBSN110N) MB1023' -> 'MBSN110N'.
    Only what the product name itself says; empty if it says nothing."""
    m = re.search(r"\(for (?:the )?([^)]+)\)", name, re.I) or re.search(
        r"\bfor (?:the )?(.+)$", name, re.I
    )
    if not m:
        return ""
    fits = m.group(1)
    if part:
        fits = re.sub(re.escape(part) + r"\s*$", "", fits, flags=re.I)
    return fits.strip(" -,")


def parse_product(html: str, category: str) -> dict | None:
    prod = next((b for b in ld_blocks(html) if b.get("@type") == "Product"), None)
    if not prod:
        return None
    sku = prod.get("sku")
    sku = sku[0] if isinstance(sku, list) and sku else sku
    part = (prod.get("mpn") or sku or "").strip()
    desc = re.sub(r"\s+", " ", BOILERPLATE.sub("", prod.get("description", "")))
    name = prod.get("name", "").strip()
    fits = fits_from_name(name, part)
    offer = prod.get("offers") or {}
    return {
        "part_number": part,
        "brand": (prod.get("brand") or {}).get("name", ""),
        "name": name,
        "category": category,
        "description": desc.strip()[:600],
        "compatible_with": fits,
        "price": offer.get("price", ""),
        "url": prod.get("url", ""),
    }


def main() -> None:
    RAW.parent.mkdir(exist_ok=True)
    seen = set()
    if RAW.exists():
        seen = {json.loads(line)["url"] for line in RAW.open()}
    with RAW.open("a") as out:
        for category, page, take in CATEGORIES:
            try:
                urls = product_urls(fetch(BASE + page))[:take]
            except Exception as exc:  # keep going on one bad page
                print("category failed", page, exc, file=sys.stderr)
                continue
            for url in urls:
                if url in seen:
                    continue
                try:
                    row = parse_product(fetch(url), category)
                except Exception as exc:
                    print("product failed", url, exc, file=sys.stderr)
                    continue
                if row and row["part_number"]:
                    out.write(json.dumps(row) + "\n")
                    out.flush()
                    seen.add(url)
                    print(len(seen), row["part_number"], row["name"][:60], flush=True)
    write_csv()


def write_csv() -> None:
    rows, parts = [], set()
    for line in RAW.open():
        row = json.loads(line)
        key = row["part_number"].upper()
        if key in parts:
            continue
        parts.add(key)
        for k in ("name", "description", "brand"):
            row[k] = html.unescape(row[k])
        row["compatible_with"] = fits_from_name(row["name"], row["part_number"])
        try:
            if float(row["price"] or 0) == 0:
                row["price"] = ""
        except ValueError:
            row["price"] = ""
        rows.append(row)
    with CSV_OUT.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("wrote", len(rows), "rows to", CSV_OUT)


if __name__ == "__main__":
    if sys.argv[1:] == ["--csv-only"]:
        write_csv()
    else:
        main()
