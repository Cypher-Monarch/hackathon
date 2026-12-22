"""Human-readable reports and CSV data management."""

from storage import TABLES, export_table_csv, import_table_csv
from utils import required


def item_history(db):
    item_id = required("Item ID")
    if item_id not in db["items"]:
        print("Item not found.")
        return
    print("\nItem:", item_id, db["items"][item_id])
    print("Display History")
    for pid, p in db["placements"].items():
        if p["item_id"] == item_id:
            print(
                pid,
                p,
                "Gallery:",
                db["galleries"].get(p["gallery_id"], {}).get("name", "Unknown"),
            )
    print("Conservation History")
    for rid, r in db["conservation"].items():
        if r["item_id"] == item_id:
            print(rid, r)


def gallery_report(db):
    gallery_id = required("Gallery ID")
    if gallery_id not in db["galleries"]:
        print("Gallery not found.")
        return
    print("\nGallery:", db["galleries"][gallery_id])
    for pid, p in db["placements"].items():
        if p["gallery_id"] == gallery_id:
            print(
                pid,
                p,
                "Item:",
                db["items"].get(p["item_id"], {}).get("name", "Unknown"),
            )


def daily_report(db):
    day = required("Date (YYYY-MM-DD)")
    tickets = [
        t
        for t in db["tickets"].values()
        if t.get("status") == "Attended"
        and db["visitors"].get(t["visitor_id"], {}).get("visit_date") == day
    ]
    print(f"\nVisitors on {day}: {sum(int(t.get('quantity', 1)) for t in tickets)}")
    print("Tickets:", len(tickets))


def exhibition_revenue_report(db):
    for eid, e in db["exhibitions"].items():
        revenue = sum(
            float(t.get("price", 0))
            for t in db["tickets"].values()
            if t["exhibition_id"] == eid and t.get("status") != "Cancelled"
        )
        print(eid, e["title"], f"Revenue: ₹{revenue:.2f}")


def tour_report(db):
    for tid, tour in db["tours"].items():
        participants = sum(
            int(b["participants"])
            for b in db["tour_bookings"].values()
            if b["tour_id"] == tid and b["status"] in ("Booked", "Attended")
        )
        cap = int(tour["max_group_size"])
        print(
            tid,
            tour,
            f"Participants: {participants}/{cap}",
            f"Occupancy: {participants / cap * 100:.1f}%",
        )


def overall_report(db):
    valid = [t for t in db["tickets"].values() if t.get("status") != "Cancelled"]
    revenue = sum(float(t.get("price", 0)) for t in valid)
    today = __import__("datetime").date.today().isoformat()
    active = sum(
        e["start_date"] <= today <= e["end_date"] for e in db["exhibitions"].values()
    )
    print("\n========== MuseumMate Overall Report ==========")
    print("Collection items:", len(db["items"]))
    print("Galleries:", len(db["galleries"]))
    print("Active exhibitions:", active)
    print("Registered visitors:", len(db["visitors"]))
    print("Tickets (excluding cancelled):", len(valid))
    print(
        "Tour bookings:",
        sum(b["status"] != "Cancelled" for b in db["tour_bookings"].values()),
    )
    print(f"Revenue: ₹{revenue:.2f}")


def data_menu(db):
    while True:
        print("\nData Export / Import")
        print("1. Export all tables to CSV\n2. Import CSV table")
        print("3. Export one table\n0. Back")
        c = input("Choice: ").strip()
        if c == "1":
            for table in TABLES:
                print("Saved:", export_table_csv(db, table))
        elif c == "2":
            print("Tables:", ", ".join(TABLES))
            table = required("Table name")
            path = required("CSV file path")
            try:
                print("Imported records:", import_table_csv(db, table, path))
            except (OSError, ValueError) as exc:
                print("Import failed:", exc)
        elif c == "3":
            table = required("Table name")
            try:
                print("Saved:", export_table_csv(db, table))
            except ValueError as exc:
                print(exc)
        elif c == "0":
            return
        else:
            print("Invalid choice.")


def reports_menu(db):
    while True:
        print("\n Reports")
        print("1. Item-wise history\n2. Gallery-wise exhibits")
        print("3. Daily visitor report\n4. Exhibition revenue report")
        print("5. Guided-tour report\n6. Overall museum report")
        print("7. CSV import/export\n0. Back")
        c = input("Choice: ").strip()
        try:
            if c == "1":
                item_history(db)
            elif c == "2":
                gallery_report(db)
            elif c == "3":
                daily_report(db)
            elif c == "4":
                exhibition_revenue_report(db)
            elif c == "5":
                tour_report(db)
            elif c == "6":
                overall_report(db)
            elif c == "7":
                data_menu(db)
            elif c == "0":
                return
            else:
                print("Invalid choice.")
        except (ValueError, KeyError) as exc:
            print("Report error:", exc)
