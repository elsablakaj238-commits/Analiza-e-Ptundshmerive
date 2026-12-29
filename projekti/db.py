"""Lidhja me databazen dhe mbrojtja e fjalekalimeve."""
import hashlib
import hmac
import os

import pandas as pd
import psycopg
from dotenv import load_dotenv

load_dotenv()


def connect():
    return psycopg.connect(
        host="localhost", port=5432, dbname="patundshmeria",
        user="postgres", password=os.environ["DB_PASSWORD"],
    )


def query(sql, params=()):
    """Ekzekuton nje SELECT dhe kthen rezultatin si tabele."""
    with connect() as conn, conn.cursor() as cur:
        cur.execute(sql, params)
        columns = [c.name for c in cur.description]
        return pd.DataFrame(cur.fetchall(), columns=columns)


def hash_password(password, salt=None):
    """Fjalekalimi nuk ruhet kurre si tekst, vetem si 'hash'."""
    salt = salt or os.urandom(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return salt.hex() + ":" + digest.hex()


def check_password(password, stored):
    salt = bytes.fromhex(stored.split(":")[0])
    return hmac.compare_digest(hash_password(password, salt), stored)
