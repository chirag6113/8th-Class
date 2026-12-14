"""Starts SmartHealth AI, or manages it from the command line.

  python run.py                 start the website on http://localhost:5000
  python run.py create-admin    create an administrator account
"""
import getpass
import os
import sys

from pymongo.errors import DuplicateKeyError, PyMongoError

from app import create_app
from app import validate as v
from app.routes.auth import create_user

PASSWORD_HELP = "Use at least 8 characters with a letter and a number."


def create_admin(app):
    data = {"name": input("Name: "), "email": input("Email: "), "age": input("Age: "), "password": getpass.getpass("Password (hidden): ")}
    if data["password"] != getpass.getpass("Repeat password: "):
        sys.exit("The passwords do not match. Nothing was created.")
    try:
        user = create_user(app.db, v.text(data, "name", 2, 80), v.email(data), v.whole(data, "age", 13, 120), v.password(data), role="admin")
    except v.Invalid as e:
        sys.exit(f"Check the {e.field}. {PASSWORD_HELP if e.field == 'password' else ''}")
    except DuplicateKeyError:
        sys.exit("An account with that email already exists.")
    print(f"Administrator {user['email']} created. Log in on the website to open the admin panel.")


if __name__ == "__main__":
    try:
        app = create_app()
    except PyMongoError:
        sys.exit("Cannot reach MongoDB. Start the MongoDB service, or set MONGO_URI in backend/.env, then try again.")
    if sys.argv[1:] == ["create-admin"]:
        create_admin(app)
    else:
        from waitress import serve
        port = int(os.getenv("PORT", "5000"))
        print(f"SmartHealth AI is running at http://localhost:{port}  (press Ctrl+C to stop)")
        serve(app, host=os.getenv("HOST", "127.0.0.1"), port=port)
