"""Collection, gallery, exhibition, placement and conservation services."""

from utils import (
    choose,
    integer,
    iso_date,
    number,
    prompt,
    required,
    show_records,
    unique_id,
)


def add_item(db):
    rid = unique_id(db["items"], "Item ID")
    db["items"][rid] = {
        "name": required("Item name"),
        "category": required("Category"),
        "period": required("Period"),
        "origin": required("Origin"),
        "acquisition_date": iso_date("Acquisition date"),
        "status": choose(
            "Status", ["Available", "Displayed", "Under Conservation"], "Available"
        ),
        "copies": integer("Number of copies", 1, 1),
    }


def add_gallery(db):
    rid = unique_id(db["galleries"], "Gallery ID")
    db["galleries"][rid] = {
        "name": required("Gallery name"),
        "floor": required("Floor"),
        "capacity": integer("Visitor capacity", 1),
        "theme": required("Theme"),
    }


def add_exhibition(db):
    rid = unique_id(db["exhibitions"], "Exhibition ID")
    start, end = iso_date("Start date"), iso_date("End date")
    if end < start:
        raise ValueError("End date cannot be before start date.")
    db["exhibitions"][rid] = {
        "title": required("Title"),
        "theme": required("Theme"),
        "start_date": start,
        "end_date": end,
        "entry_fee": number("Entry fee", 0),
    }


def place_item(db):
    rid = unique_id(db["placements"], "Placement ID")
    item_id, gallery_id = required("Item ID"), required("Gallery ID")
    if item_id not in db["items"] or gallery_id not in db["galleries"]:
        raise ValueError("Item or gallery does not exist.")
    start, end = iso_date("Display start date"), iso_date("Display end date")
    if end < start:
        raise ValueError("Display end cannot precede display start.")
    item = db["items"][item_id]
    simultaneous = 0
    for p in db["placements"].values():
        if (
            p["item_id"] == item_id
            and start <= p["end_date"]
            and p["start_date"] <= end
        ):
            simultaneous += 1
    if simultaneous >= int(item.get("copies", 1)):
        raise ValueError(
            "All recorded copies of this item are already placed during that period."
        )
    db["placements"][rid] = {
        "item_id": item_id,
        "gallery_id": gallery_id,
        "start_date": start,
        "end_date": end,
    }
    item["status"] = "Displayed"


def add_conservation(db):
    rid = unique_id(db["conservation"], "Conservation record ID")
    item_id = required("Item ID")
    if item_id not in db["items"]:
        raise ValueError("Item does not exist.")
    db["conservation"][rid] = {
        "item_id": item_id,
        "inspection_date": iso_date("Inspection date"),
        "condition": required("Condition"),
        "required_action": required("Required action"),
        "next_inspection_date": iso_date("Next inspection date"),
    }


def update_record(db, table, fields):
    rid = required("Record ID")
    if rid not in db[table]:
        raise ValueError("Record not found.")
    record = db[table][rid]
    print("Press Enter to retain an existing value.")
    for field in fields:
        record[field] = prompt(field.replace("_", " ").title(), record.get(field, ""))


def delete_record(db, table):
    rid = required("ID to delete")
    if rid not in db[table]:
        raise ValueError("Record not found.")
    # Prevent deletion when another record references this record.
    references = {
        "items": (("placements", "item_id"), ("conservation", "item_id")),
        "galleries": (("placements", "gallery_id"),),
        "exhibitions": (("tickets", "exhibition_id"),),
    }
    for other_table, field in references.get(table, ()):
        if any(r.get(field) == rid for r in db[other_table].values()):
            raise ValueError(f"Cannot delete: referenced by {other_table}.")
    del db[table][rid]


def manage_basic(db, table, add_func, fields):
    while True:
        print(
            f"\n{table.capitalize()}:\n1. Add\n2. List\n3. Search\n4. Update\n5. Delete\n0. Back"
        )
        choice = input("Choice: ").strip()
        try:
            if choice == "1":
                add_func(db)
            elif choice == "2":
                show_records(db[table])
            elif choice == "3":
                rid = required("ID")
                print(db[table].get(rid, "Not found"))
            elif choice == "4":
                update_record(db, table, fields)
            elif choice == "5":
                delete_record(db, table)
            elif choice == "0":
                return
            else:
                print("Invalid choice.")
        except (ValueError, KeyError) as exc:
            print("Error:", exc)


def collection_menu(db):
    while True:
        print("\nCollection & Exhibitions")
        print("1. Items\n2. Galleries\n3. Exhibitions\n4. Place item")
        print("5. List placements\n6. Conservation records\n0. Back")
        c = input("Choice: ").strip()
        if c == "1":
            manage_basic(
                db,
                "items",
                add_item,
                [
                    "name",
                    "category",
                    "period",
                    "origin",
                    "acquisition_date",
                    "status",
                    "copies",
                ],
            )
        elif c == "2":
            manage_basic(
                db, "galleries", add_gallery, ["name", "floor", "capacity", "theme"]
            )
        elif c == "3":
            manage_basic(
                db,
                "exhibitions",
                add_exhibition,
                ["title", "theme", "start_date", "end_date", "entry_fee"],
            )
        elif c == "4":
            try:
                place_item(db)
            except ValueError as exc:
                print("Error:", exc)
        elif c == "5":
            show_records(db["placements"])
        elif c == "6":
            while True:
                print("1. Add\n2. List\n3. Delete\n0. Back")
                x = input("Choice: ").strip()
                try:
                    if x == "1":
                        add_conservation(db)
                    elif x == "2":
                        show_records(db["conservation"])
                    elif x == "3":
                        delete_record(db, "conservation")
                    elif x == "0":
                        break
                except ValueError as exc:
                    print("Error:", exc)
        elif c == "0":
            return
