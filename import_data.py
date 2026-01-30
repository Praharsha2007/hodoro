from app import app, db, Issue
import csv

with app.app_context():

    with open("issues.csv", newline="", encoding="latin-1", errors="replace") as file:
        reader = csv.DictReader(file)

        print("CSV Headers:", reader.fieldnames)

        batch = []

        for row in reader:
            issue = Issue(
                city=(row.get("DISTRICTNAME") or "").strip(),
                state="Karnataka",
                tags=(row.get("Accident_Classification") or "").strip(),
                vehicles=(row.get("Noofvehicle_involved") or "").strip(),
                longitude=(row.get("Longitude") or "").strip(),
                latitude=(row.get("Latitude") or "").strip(),
                severity=(row.get("Severity") or "").strip(),
                road=(row.get("Accident_Road") or "").strip() 

            )
            batch.append(issue)

        db.session.bulk_save_objects(batch)
        db.session.commit()

print("Import Completed Successfully")
