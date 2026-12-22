"""Persistence layer: JSON database plus CSV import/export helpers."""

import csv
import json
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent / "data"
DB_FILE = DATA_DIR / "museum_data.json"

TABLES = (
    "items",
    "galleries",
    "exhibitions",
    "placements",
    "conservation",
    "visitors",
    "tickets",
    "tours",
    "tour_bookings",
)


def empty_db():
    return {name: {} for name in TABLES}


def load_db():
    DATA_DIR.mkdir(exist_ok=True)
    if not DB_FILE.exists():
        return empty_db()
    try:
        with DB_FILE.open("r", encoding="utf-8") as f:
            data = json.load(f)
        if not isinstance(data, dict):
            raise TypeError("Database root must be an object.")
        for table in TABLES:
            data.setdefault(table, {})
            if not isinstance(data[table], dict):
                raise TypeError(f"'{table}' must be an object.")
        return data
    except (OSError, json.JSONDecodeError, ValueError) as exc:
        raise RuntimeError(f"Cannot load {DB_FILE}: {exc}") from exc


def save_db(data):
    DATA_DIR.mkdir(exist_ok=True)
    temp = DB_FILE.with_suffix(".tmp")
    with temp.open("w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    temp.replace(DB_FILE)


def export_table_csv(data, table):
    if table not in TABLES:
        raise ValueError("Unknown table.")
    DATA_DIR.mkdir(exist_ok=True)
    path = DATA_DIR / f"{table}.csv"
    records = data[table]
    fields = ["id"]
    for record in records.values():
        for key in record:
            if key not in fields:
                fields.append(key)
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        for record_id, record in records.items():
            row = {"id": record_id, **record}
            for key, value in row.items():
                if isinstance(value, (list, dict)):
                    row[key] = json.dumps(value, ensure_ascii=False)
            writer.writerow(row)
    return path


def import_table_csv(data, table, path):
    """Merge CSV records into a table. JSON-looking cells are decoded."""
    if table not in TABLES:
        raise ValueError("Unknown table.")
    count = 0
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            record_id = row.pop("id", "").strip()
            if not record_id:
                continue
            cleaned = {}
            for key, value in row.items():
                value = value.strip() if isinstance(value, str) else value
                if value == "":
                    cleaned[key] = ""
                    continue
                if value.startswith(("[", "{")):
                    try:
                        value = json.loads(value)
                    except json.JSONDecodeError:
                        pass
                cleaned[key] = value
            data[table][record_id] = cleaned
            count += 1
    return count
