"""Input, date, formatting and generic record helpers."""

from datetime import date, datetime


def prompt(label, default=None):
    suffix = f" [{default}]" if default is not None else ""
    value = input(f"{label}{suffix}: ").strip()
    return value if value else (str(default) if default is not None else "")


def required(label, default=None):
    while True:
        value = prompt(label, default)
        if value:
            return value
        print("This field is required.")


def integer(label, minimum=0, default=None):
    while True:
        try:
            value = int(prompt(label, default))
            if value >= minimum:
                return value
        except ValueError:
            pass
        print(f"Enter a whole number >= {minimum}.")


def number(label, minimum=0.0, default=None):
    while True:
        try:
            value = float(prompt(label, default))
            if value >= minimum:
                return value
        except ValueError:
            pass
        print(f"Enter a number >= {minimum}.")


def iso_date(label, default=None):
    while True:
        value = prompt(f"{label} (YYYY-MM-DD)", default)
        try:
            date.fromisoformat(value)
            return value
        except ValueError:
            print("Invalid date. Use YYYY-MM-DD.")


def iso_time(label, default=None):
    while True:
        value = prompt(f"{label} (HH:MM)", default)
        try:
            datetime.strptime(value, "%H:%M")
            return value
        except ValueError:
            print("Invalid time. Use HH:MM.")


def yes_no(label, default="n"):
    return prompt(f"{label} (y/n)", default).lower() in ("y", "yes")


def choose(label, options, default=None):
    options_text = "/".join(options)
    while True:
        value = prompt(f"{label} ({options_text})", default)
        if value in options:
            return value
        print("Choose one of:", options_text)


def show_records(records):
    if not records:
        print("No records.")
        return
    for record_id, record in records.items():
        print(f"\n[{record_id}]")
        for key, value in record.items():
            print(f"  {key.replace('_', ' ').title()}: {value}")


def get_record(records, record_id, kind):
    if record_id not in records:
        raise ValueError(f"{kind} '{record_id}' does not exist.")
    return records[record_id]


def unique_id(records, label):
    while True:
        record_id = required(label)
        if record_id not in records:
            return record_id
        print("That ID already exists.")
