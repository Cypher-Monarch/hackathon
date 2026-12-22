"""Visitor registration, ticketing, tour scheduling and booking services."""

from utils import (
    choose,
    integer,
    iso_date,
    iso_time,
    required,
    show_records,
    unique_id,
)

TICKET_PRICES = {"Adult": 200.0, "Student": 100.0, "Child": 50.0}
GROUP_DISCOUNT_RATE = 0.15
GROUP_MINIMUM = 5


def add_visitor(db):
    rid = unique_id(db["visitors"], "Visitor ID")
    db["visitors"][rid] = {
        "name": required("Name"),
        "contact": required("Contact number"),
        "category": choose("Visitor category", ["Adult", "Student", "Child", "Group"]),
        "visit_date": iso_date("Visit date"),
    }


def ticket_total(ticket_type, quantity, exhibition_fee):
    if ticket_type == "Group":
        base = float(exhibition_fee) * quantity
        discount = GROUP_DISCOUNT_RATE if quantity >= GROUP_MINIMUM else 0
        return round(base * (1 - discount), 2)
    return round((TICKET_PRICES[ticket_type] + float(exhibition_fee)) * quantity, 2)


def add_ticket(db):
    rid = unique_id(db["tickets"], "Ticket ID")
    visitor_id, exhibition_id = required("Visitor ID"), required("Exhibition ID")
    if visitor_id not in db["visitors"] or exhibition_id not in db["exhibitions"]:
        raise ValueError("Visitor or exhibition does not exist.")
    ticket_type = choose("Ticket type", ["Adult", "Student", "Child", "Group"])
    quantity = integer("Number of visitors", 1, 1)
    fee = db["exhibitions"][exhibition_id]["entry_fee"]
    price = ticket_total(ticket_type, quantity, fee)
    db["tickets"][rid] = {
        "visitor_id": visitor_id,
        "exhibition_id": exhibition_id,
        "ticket_type": ticket_type,
        "quantity": quantity,
        "price": price,
        "status": "Booked",
    }
    print(f"Ticket total: ₹{price:.2f}")


def add_tour(db):
    rid = unique_id(db["tours"], "Tour ID")
    gallery_ids = [
        x.strip()
        for x in required("Gallery IDs (comma-separated)").split(",")
        if x.strip()
    ]
    if not gallery_ids or any(g not in db["galleries"] for g in gallery_ids):
        raise ValueError("Enter one or more valid gallery IDs.")
    db["tours"][rid] = {
        "guide_name": required("Guide name"),
        "gallery_list": gallery_ids,
        "date": iso_date("Tour date"),
        "time": iso_time("Tour time"),
        "max_group_size": integer("Maximum group size", 1),
    }


def book_tour(db):
    rid = unique_id(db["tour_bookings"], "Booking ID")
    tour_id, visitor_id = required("Tour ID"), required("Visitor ID")
    if tour_id not in db["tours"] or visitor_id not in db["visitors"]:
        raise ValueError("Tour or visitor does not exist.")
    participants = integer("Participants", 1, 1)
    tour = db["tours"][tour_id]
    used = sum(
        int(b["participants"])
        for b in db["tour_bookings"].values()
        if b["tour_id"] == tour_id and b["status"] == "Booked"
    )
    if used + participants > int(tour["max_group_size"]):
        raise ValueError(
            f"Capacity exceeded: {used}/{tour['max_group_size']} already booked."
        )
    db["tour_bookings"][rid] = {
        "tour_id": tour_id,
        "visitor_id": visitor_id,
        "participants": participants,
        "status": "Booked",
    }


def change_status(db, table, allowed):
    rid = required("Record ID")
    if rid not in db[table]:
        raise ValueError("Record not found.")
    db[table][rid]["status"] = choose("New status", allowed)


def ticket_receipt(db):
    rid = required("Ticket ID")
    if rid not in db["tickets"]:
        raise ValueError("Ticket not found.")
    t = db["tickets"][rid]
    visitor = db["visitors"][t["visitor_id"]]
    exhibition = db["exhibitions"][t["exhibition_id"]]
    print("\n===== MuseumMate Ticket =====")
    print("Ticket:", rid, "| Visitor:", visitor["name"])
    print("Exhibition:", exhibition["title"], "| Type:", t["ticket_type"])
    print("Quantity:", t["quantity"], "| Status:", t["status"])
    print(f"Total: ₹{float(t['price']):.2f}")
    print("=============================")


def visitor_menu(db):
    while True:
        print("\nVisitors and Tickets")
        print("1. Register visitor\n2. List visitors\n3. Generate ticket")
        print("4. List tickets\n5. Update ticket status\n6. Print receipt\n0. Back")
        c = input("Choice: ").strip()
        try:
            if c == "1":
                add_visitor(db)
            elif c == "2":
                show_records(db["visitors"])
            elif c == "3":
                add_ticket(db)
            elif c == "4":
                show_records(db["tickets"])
            elif c == "5":
                change_status(
                    db, "tickets", ["Booked", "Attended", "Cancelled", "Missed"]
                )
            elif c == "6":
                ticket_receipt(db)
            elif c == "0":
                return
            else:
                print("Invalid choice.")
        except (ValueError, KeyError) as exc:
            print("Error:", exc)


def tour_menu(db):
    while True:
        print("\nGuided Tour")
        print("1. Schedule tour\n2. List tours\n3. Book tour\n4. List bookings")
        print("5. Update booking status\n6. Booking summary\n0. Back")
        c = input("Choice: ").strip()
        try:
            if c == "1":
                add_tour(db)
            elif c == "2":
                show_records(db["tours"])
            elif c == "3":
                book_tour(db)
            elif c == "4":
                show_records(db["tour_bookings"])
            elif c == "5":
                change_status(
                    db, "tour_bookings", ["Booked", "Attended", "Cancelled", "Missed"]
                )
            elif c == "6":
                for bid, b in db["tour_bookings"].items():
                    if b["status"] != "Cancelled":
                        tour = db["tours"].get(b["tour_id"], {})
                        print(bid, b, "Guide:", tour.get("guide_name", "Unknown"))
            elif c == "0":
                return
            else:
                print("Invalid choice.")
        except (ValueError, KeyError) as exc:
            print("Error:", exc)
