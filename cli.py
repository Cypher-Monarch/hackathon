"""Application entry point and top-level menu."""

from analytics import analytics_menu
from collection import collection_menu
from reports import reports_menu
from storage import load_db, save_db
from visitors import tour_menu, visitor_menu


def run():
    try:
        db = load_db()
    except RuntimeError as exc:
        print(exc)
        print("Fix the JSON file or move it aside to start with an empty database.")
        return
    while True:
        print("\n====================================")
        print("             MuseumMate               ")
        print("======================================")
        print("1. Collection / Galleries / Exhibitions")
        print("2. Visitors / Tickets")
        print("3. Guided Tours")
        print("4. Collection & Visitor Analytics")
        print("5. Reports & Data Management")
        print("6. Save")
        print("0. Save and Exit")
        choice = input("Select: ").strip()
        try:
            if choice == "1":
                collection_menu(db)
            elif choice == "2":
                visitor_menu(db)
            elif choice == "3":
                tour_menu(db)
            elif choice == "4":
                analytics_menu(db)
            elif choice == "5":
                reports_menu(db)
            elif choice == "6":
                save_db(db)
                print("Saved.")
            elif choice == "0":
                save_db(db)
                print("Saved. Goodbye.")
                break
            else:
                print("Invalid choice.")
        except (ValueError, KeyError, OSError) as exc:
            print("Operation failed:", exc)
        # Persist after each top-level operation so accidental exits lose less data.
        try:
            save_db(db)
        except OSError as exc:
            print("Warning: save failed:", exc)
