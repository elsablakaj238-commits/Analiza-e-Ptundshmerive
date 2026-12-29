"""Lexon CSV-ne, pastron te dhenat dhe i ruan ne PostgreSQL."""
import os
import pandas as pd

CSV_FILE = "sample_2500_csv.csv"


def to_area(column):
    """'1 000 m²' -> 1000.0 ; vlerat e pavlefshme behen bosh."""
    text = column.str.replace("m²", "", regex=False).str.replace(r"\s", "", regex=True)
    return pd.to_numeric(text, errors="coerce")


def clean(df):
    """Kthen dy tabela: rreshtat e pranuar dhe te refuzuar (me arsye)."""
    df = df.copy()
    df["row_num"] = df.index + 2  # rreshti 1 eshte titulli i kolonave
    df["total_area"] = to_area(df["apartment_total_area"])
    df["living_area"] = to_area(df["apartment_living_area"])

    # Vlerat e pamundura behen bosh (rreshti ruhet)
    year = "building_construction_year"
    df.loc[~df[year].between(1800, 2035), year] = None
    df.loc[~df["apartment_bedrooms"].between(0, 20), "apartment_bedrooms"] = None
    df.loc[df["apartment_floor"] > df["building_total_floors"], "apartment_floor"] = None
    df.loc[df["living_area"] <= 0, "living_area"] = None

    # Rreshtat qe refuzohen
    compare = [c for c in df.columns if c not in ("url", "image", "row_num")]
    df["reason"] = None
    rules = [
        (df["country"].isna() | df["location"].isna(), "mungon shteti ose lokacioni"),
        (~(df["price_in_USD"] > 0), "mungon cmimi"),
        (~(df["total_area"] > 0), "mungon siperfaqja"),
        (df.duplicated(subset=compare), "rresht i perseritur"),
    ]
    for mask, reason in rules:
        df.loc[mask & df["reason"].isna(), "reason"] = reason

    return df[df["reason"].isna()], df[df["reason"].notna()]


def value(x):
    """Vlera bosh e pandas -> NULL ne databaze."""
    return None if pd.isna(x) else x


def whole(x):
    return None if pd.isna(x) else int(x)


def get_id(cur, sql, params):
    cur.execute(sql, params)
    return cur.fetchone()[0]


def save(good, bad, total):
    import psycopg
    from dotenv import load_dotenv

    load_dotenv()  # fjalekalimi lexohet nga skedari .env
    with psycopg.connect(
        host="localhost", port=5432, dbname="patundshmeria",
        user="postgres", password=os.environ["DB_PASSWORD"],
    ) as conn, conn.cursor() as cur:
        import_id = get_id(
            cur,
            "INSERT INTO imports (file_name, rows_total) VALUES (%s, %s) RETURNING id",
            (CSV_FILE, total),
        )
        rejected = [(import_id, int(r.row_num), r.reason) for r in bad.itertuples()]
        accepted = 0
        for r in good.to_dict("records"):
            country_id = get_id(
                cur,
                "INSERT INTO countries (name) VALUES (%s) "
                "ON CONFLICT (name) DO UPDATE SET name = EXCLUDED.name RETURNING id",
                (r["country"],),
            )
            location_id = get_id(
                cur,
                "INSERT INTO locations (country_id, name) VALUES (%s, %s) "
                "ON CONFLICT (country_id, name) DO UPDATE SET name = EXCLUDED.name RETURNING id",
                (country_id, r["location"]),
            )
            cur.execute(
                "INSERT INTO properties (location_id, import_id, title, construction_year, "
                "total_floors, floor, rooms, bedrooms, bathrooms, total_area, living_area, "
                "price_usd, url) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) "
                "ON CONFLICT (url) DO NOTHING",
                (
                    location_id, import_id, r["title"],
                    whole(r["building_construction_year"]),
                    whole(r["building_total_floors"]),
                    whole(r["apartment_floor"]),
                    whole(r["apartment_rooms"]),
                    whole(r["apartment_bedrooms"]),
                    whole(r["apartment_bathrooms"]),
                    r["total_area"], value(r["living_area"]),
                    r["price_in_USD"], value(r["url"]),
                ),
            )
            if cur.rowcount == 1:
                accepted += 1
            else:
                rejected.append((import_id, int(r["row_num"]), "ekziston ne databaze"))

        cur.executemany(
            "INSERT INTO rejected_rows (import_id, row_num, reason) VALUES (%s, %s, %s)",
            rejected,
        )
        cur.execute(
            "UPDATE imports SET rows_accepted = %s, rows_rejected = %s WHERE id = %s",
            (accepted, len(rejected), import_id),
        )
    print(f"Gjithsej: {total}  Pranuar: {accepted}  Refuzuar: {len(rejected)}")


if __name__ == "__main__":
    data = pd.read_csv(CSV_FILE)
    good_rows, bad_rows = clean(data)
    save(good_rows, bad_rows, len(data))
