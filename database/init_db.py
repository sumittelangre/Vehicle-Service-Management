"""Creates all tables and the default admin account.

Run from the project folder:  python database/init_db.py
Safe to run again: existing tables and the admin account are left untouched.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app, db
from app.models import ROLE_ADMIN, User


def create_default_admin():
    name = os.environ.get("ADMIN_NAME", "Administrator")
    email = os.environ.get("ADMIN_EMAIL", "").strip().lower()
    password = os.environ.get("ADMIN_PASSWORD", "")

    if not email or not password:
        print("ADMIN_EMAIL and ADMIN_PASSWORD must be set in .env")
        sys.exit(1)

    if User.query.filter_by(email=email).first():
        print(f"Admin {email} already exists.")
        return

    admin = User(name=name, email=email, role=ROLE_ADMIN)
    admin.set_password(password)
    db.session.add(admin)
    db.session.commit()
    print(f"Admin created: {email}")


if __name__ == "__main__":
    app = create_app()
    with app.app_context():
        db.create_all()
        print("Tables created.")
        create_default_admin()
