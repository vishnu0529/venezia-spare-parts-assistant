"""Load data/catalogue.csv into Qdrant: one chunk per product.

Part number and brand go in the chunk text (so BM25 and embeddings see them)
and in the payload (so citations and exact lookup can use them).
"""

import csv
import uuid
from pathlib import Path

CATALOGUE = Path(__file__).resolve().parent.parent / "data" / "catalogue.csv"
FIELDS = [
    "part_number",
    "brand",
    "name",
    "category",
    "description",
    "compatible_with",
    "price",
    "url",
]


def load_rows(path: Path = CATALOGUE) -> list[dict]:
    with path.open(newline="", encoding="utf-8") as f:
        return [
            {k: (row.get(k) or "").strip() for k in FIELDS} for row in csv.DictReader(f)
        ]


def row_to_text(row: dict) -> str:
    lines = [
        f"Part number: {row['part_number']}",
        f"Brand: {row['brand']}",
        f"Product: {row['name']}",
        f"Category: {row['category']}",
    ]
    if row["description"] and row["description"] != row["name"]:
        lines.append(f"Details: {row['description']}")
    if row["compatible_with"]:
        lines.append(f"Fits: {row['compatible_with']}")
    if row["price"]:
        lines.append(f"Price: £{row['price']}")
    return "\n".join(lines)


def row_to_chunk(row: dict) -> dict:
    chunk_id = str(uuid.uuid5(uuid.NAMESPACE_URL, "venezia:" + row["part_number"]))
    return {"chunk_id": chunk_id, "text": row_to_text(row), **row}


def ingest(path: Path = CATALOGUE) -> int:
    from assistant import vector_store

    rows = load_rows(path)
    vector_store.reset_collection()
    return vector_store.upsert_chunks([row_to_chunk(r) for r in rows])


if __name__ == "__main__":
    print("Indexed", ingest(), "products")
