from app import app, db, Issue
import csv

def safe_int(value):
    try:
        return int(float(value))
    except:
        return 0

def safe_float(value):
    try:
        return float(value)
    except:
        return None

with app.app_context():

    print("Clearing old data...")
    Issue.query.delete()
    db.session.commit()

    inserted = 0
    skipped = 0

    with open("issues.csv", newline="", encoding="latin-1", errors="replace") as file:
        reader = csv.DictReader(file)

        print("CSV Headers:", reader.fieldnames)

        batch = []

        for row in reader:

            lat = safe_float(row.get("Latitude"))
            lon = safe_float(row.get("Longitude"))

            if lat is None or lon is None:
                skipped += 1
                continue

            city = (row.get("DISTRICTNAME") or "").strip()

            if not city:
                skipped += 1
                continue

            issue = Issue(
                city=city,
                state="Karnataka",
                tags=(row.get("Accident_Classification") or "").strip(),
                vehicles=safe_int(row.get("Noofvehicle_involved")),
                longitude=lon,
                latitude=lat,
                severity=(row.get("Severity") or "").strip(),
                road=(row.get("Accident_Road") or "").strip()
            )

            batch.append(issue)
            inserted += 1

            if len(batch) >= 500:
                db.session.bulk_save_objects(batch)
                db.session.commit()
                batch = []

        if batch:
            db.session.bulk_save_objects(batch)
            db.session.commit()

    print(f"Import Completed Successfully")
    print(f"Inserted: {inserted}")
    print(f"Skipped: {skipped}")
from app import app, db, Issue
import csv

def safe_int(value):
    try:
        return int(float(value))
    except:
        return 0

def safe_float(value):
    try:
        return float(value)
    except:
        return None

with app.app_context():

    print("Clearing old data...")
    Issue.query.delete()
    db.session.commit()

    inserted = 0
    skipped = 0

    with open("issues.csv", newline="", encoding="latin-1", errors="replace") as file:
        reader = csv.DictReader(file)

        print("CSV Headers:", reader.fieldnames)

        batch = []

        for row in reader:

            lat = safe_float(row.get("Latitude"))
            lon = safe_float(row.get("Longitude"))

            if lat is None or lon is None:
                skipped += 1
                continue

            city = (row.get("DISTRICTNAME") or "").strip()

            if not city:
                skipped += 1
                continue

            issue = Issue(
                city=city,
                state="Karnataka",
                tags=(row.get("Accident_Classification") or "").strip(),
                vehicles=safe_int(row.get("Noofvehicle_involved")),
                longitude=lon,
                latitude=lat,
                severity=(row.get("Severity") or "").strip(),
                road=(row.get("Accident_Road") or "").strip()
            )

            batch.append(issue)
            inserted += 1

            if len(batch) >= 500:
                db.session.bulk_save_objects(batch)
                db.session.commit()
                batch = []

        if batch:
            db.session.bulk_save_objects(batch)
            db.session.commit()

    print(f"Import Completed Successfully")
    print(f"Inserted: {inserted}")
    print(f"Skipped: {skipped}")
