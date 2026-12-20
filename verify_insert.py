"""Run one real form submission and read it back from the configured MongoDB."""

import argparse
import secrets
from urllib.parse import urlsplit

from pymongo.errors import PyMongoError

from app import app, configure_terminal, registrations


def verify():
    uri = app.config["MONGODB_URI"]
    if not uri:
        raise SystemExit("Set MONGODB_URI in .env before running this check.")
    email = f"test-{secrets.token_hex(4)}@example.com"
    try:
        collection = registrations(app)
        server = collection.database.client
        server.admin.command("ping")
        local = uri.startswith(("mongodb://127.0.0.1:", "mongodb://localhost:"))
        print("Database:", "Local MongoDB" if local else "Configured MongoDB server")
        print("Collection:", collection.full_name)
        with app.test_client() as client:
            response = client.get("/")
            if response.status_code != 200:
                raise SystemExit("The form did not load.")
            with client.session_transaction() as session:
                token = session["csrf"]
            response = client.post("/", data={
                "csrf": token, "name": "Test Student",
                "email": email, "workshop": "flask",
            })
            location = urlsplit(response.headers.get("Location", "")).path
            print("POST / ->", response.status_code, location)
            if response.status_code != 303 or location != "/success":
                raise SystemExit("Registration was not confirmed. Check the app configuration.")
            page = client.get(location)
            if page.status_code != 200 or b"Data submitted successfully" not in page.data:
                raise SystemExit("The confirmation page did not load.")
            print("GET /success -> 200 Data submitted successfully")

        saved = collection.find_one({"email": email})
        if not saved or saved["name"] != "Test Student" or saved["workshop"] != "flask":
            raise SystemExit("The database readback did not match the test registration.")
        print("Saved email:", saved["email"])
        print("Workshop:", saved["workshop"])
        print("Document ID:", saved["_id"])
        print("PASS: MongoDB returned the submitted document.")
    except (PyMongoError, ValueError, TypeError) as exc:
        raise SystemExit(f"Database check failed ({type(exc).__name__}). Check your .env and network access.") from None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--submit-sample", action="store_true", required=True,
                        help="Insert one sample registration and leave it available for inspection.")
    parser.parse_args()
    configure_terminal(app)
    verify()
