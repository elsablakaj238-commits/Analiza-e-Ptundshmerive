"""Ekzekutohet nje here: shton fotot ne databaze dhe vendos ngjyrat."""
from pathlib import Path

import pandas as pd

from db import connect

data = pd.read_csv("sample_2500_csv.csv").dropna(subset=["url", "image"])

with connect() as conn, conn.cursor() as cur:
    cur.execute("ALTER TABLE properties ADD COLUMN IF NOT EXISTS image_url TEXT")
    cur.executemany(
        "UPDATE properties SET image_url = %s WHERE url = %s",
        list(zip(data["image"], data["url"])),
    )

Path(".streamlit").mkdir(exist_ok=True)
Path(".streamlit/config.toml").write_text(
    '[theme]\nbase = "light"\nprimaryColor = "#1d4ed8"\n', encoding="utf-8"
)
print("Gati! Fotot dhe ngjyrat u shtuan.")
