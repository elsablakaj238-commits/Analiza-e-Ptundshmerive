"""Krijon nje perdorues te ri (admin ose user)."""
from getpass import getpass

from db import connect, hash_password

username = input("Emri i perdoruesit: ").strip()
password = getpass("Fjalekalimi (nuk shfaqet kur shkruan): ")
role = input("Roli (admin / user): ").strip().lower()

if not username or len(password) < 8 or role not in ("admin", "user"):
    print("Gabim: duhet emer, fjalekalim me se paku 8 shenja dhe roli admin ose user.")
else:
    with connect() as conn:
        cur = conn.execute(
            "INSERT INTO users (username, password_hash, role) VALUES (%s, %s, %s) "
            "ON CONFLICT (username) DO NOTHING",
            (username, hash_password(password), role),
        )
        print("Perdoruesi u krijua." if cur.rowcount else "Ky emer ekziston.")
