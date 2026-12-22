"""Analytics functions. Cancelled and missed tickets are excluded from attendance."""

from collections import Counter
from datetime import date, timedelta


def attendance_tickets(db):
    return [t for t in db["tickets"].values() if t.get("status") == "Attended"]


def visitor_counts_by_day(db):
    counts = Counter()
    for t in attendance_tickets(db):
        v = db["visitors"].get(t["visitor_id"])
        if v:
            counts[v["visit_date"]] += int(t.get("quantity", 1))
    return dict(sorted(counts.items()))


def visitor_counts_by_month(db):
    counts = Counter()
    for day, count in visitor_counts_by_day(db).items():
        counts[day[:7]] += count
    return dict(sorted(counts.items()))


def visitor_counts_by_category(db):
    counts = Counter()
    for t in attendance_tickets(db):
        counts[t["ticket_type"]] += int(t.get("quantity", 1))
    return dict(counts)


def visitor_counts_by_exhibition(db):
    counts = Counter()
    for t in attendance_tickets(db):
        counts[t["exhibition_id"]] += int(t.get("quantity", 1))
    return dict(counts)


def gallery_popularity(db, on_date=None):
    """Proxy metric: count attended ticket quantities for exhibitions active on date
    that overlap a gallery's item placements. Exhibition-to-gallery links are not
    explicitly present in the brief, so this is an attribution estimate.
    """
    on_date = on_date or date.today().isoformat()
    active_exhibitions = {
        eid
        for eid, e in db["exhibitions"].items()
        if e["start_date"] <= on_date <= e["end_date"]
    }
    gallery_counts = Counter()
    for p in db["placements"].values():
        if p["start_date"] <= on_date <= p["end_date"]:
            for t in attendance_tickets(db):
                if t["exhibition_id"] in active_exhibitions:
                    gallery_counts[p["gallery_id"]] += int(t.get("quantity", 1))
    return dict(gallery_counts.most_common())


def exhibition_popularity(db):
    return dict(visitor_counts_by_exhibition(db))


def exhibition_revenue(db):
    revenue = Counter()
    for t in db["tickets"].values():
        if t.get("status") != "Cancelled":
            revenue[t["exhibition_id"]] += float(t.get("price", 0))
    return dict(revenue)


def revenue_per_visitor(db):
    revenue = sum(exhibition_revenue(db).values())
    unique_visitors = {
        t["visitor_id"] for t in db["tickets"].values() if t.get("status") == "Attended"
    }
    return round(revenue / len(unique_visitors), 2) if unique_visitors else 0.0


def tour_occupancy(db):
    result = {}
    for tour_id, tour in db["tours"].items():
        booked = sum(
            int(b["participants"])
            for b in db["tour_bookings"].values()
            if b["tour_id"] == tour_id and b["status"] in ("Booked", "Attended")
        )
        capacity = int(tour["max_group_size"])
        result[tour_id] = {
            "date": tour["date"],
            "time": tour["time"],
            "booked_participants": booked,
            "capacity": capacity,
            "occupancy_percent": round(booked / capacity * 100, 2) if capacity else 0,
        }
    return result


def popular_tour_slots(db):
    counts = Counter()
    for b in db["tour_bookings"].values():
        if b["status"] in ("Booked", "Attended"):
            tour = db["tours"].get(b["tour_id"], {})
            if tour:
                counts[tour.get("time", "Unknown")] += int(b["participants"])
    return dict(counts.most_common())


def upcoming_inspections(db, within_days=30):
    today = date.today()
    end = today + timedelta(days=within_days)
    result = {}
    for rid, record in db["conservation"].items():
        due = record.get("next_inspection_date")
        if due and today <= date.fromisoformat(due) <= end:
            result[rid] = record
    return result


def visitor_category_trends(db):
    return visitor_counts_by_category(db)


def exhibition_comparison(db):
    counts = visitor_counts_by_exhibition(db)
    return sorted(
        [
            {
                "exhibition_id": eid,
                "title": db["exhibitions"].get(eid, {}).get("title", "Unknown"),
                "visitors": count,
                "revenue": exhibition_revenue(db).get(eid, 0),
            }
            for eid, count in counts.items()
        ],
        key=lambda x: x["visitors"],
        reverse=True,
    )


def analytics_menu(db):
    reports = [
        ("Visitors by day", visitor_counts_by_day),
        ("Visitors by month", visitor_counts_by_month),
        ("Visitors by ticket category", visitor_counts_by_category),
        ("Visitors by exhibition", visitor_counts_by_exhibition),
        ("Most visited galleries (estimated)", gallery_popularity),
        ("Exhibition revenue", exhibition_revenue),
        ("Average revenue per unique attending visitor", revenue_per_visitor),
        ("Tour occupancy", tour_occupancy),
        ("Popular tour time slots", popular_tour_slots),
        ("Upcoming conservation inspections (30 days)", upcoming_inspections),
        ("Exhibition comparison", exhibition_comparison),
    ]
    while True:
        print("\n Analytics")
        for i, (label, _) in enumerate(reports, 1):
            print(f"{i}. {label}")
        print("0. Back")
        choice = input("Choice: ").strip()
        if choice == "0":
            return
        if choice.isdigit() and 1 <= int(choice) <= len(reports):
            try:
                print(reports[int(choice) - 1][1](db))
            except (ValueError, KeyError) as exc:
                print("Could not calculate:", exc)
        else:
            print("Invalid choice.")
