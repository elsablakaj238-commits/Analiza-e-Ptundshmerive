"""Pika 4: analiza e faktoreve qe ndikojne ne cmim."""
from db import query

# 1) Marrja e te dhenave nga databaza
data = query("""
    SELECT c.name AS country,
           p.total_area::float AS total_area,
           p.rooms, p.bedrooms, p.bathrooms, p.floor,
           p.construction_year,
           p.price_usd::float AS price
    FROM properties p
    JOIN locations l ON l.id = p.location_id
    JOIN countries c ON c.id = l.country_id
""")

# 2) Sa vlera mungojne
print("Numri i pronave:", len(data))
print("Sa % e vlerave mungojne:")
print((data.isna().mean() * 100).round(1))

# 3) Cilet faktore numerike lidhen me cmimin
print("\nLidhja me cmimin (korrelacioni Spearman):")
numbers = data.drop(columns="country")
print(numbers.corr(method="spearman")["price"].drop("price").round(2))

# 4) Cmimi sipas shtetit
print("\nSipas shtetit (vetem shtetet me 30+ prona):")
data["price_m2"] = data["price"] / data["total_area"]
by_country = data.groupby("country").agg(
    properties=("price", "size"),
    median_price=("price", "median"),
    median_m2=("price_m2", "median"),
)
big = by_country[by_country["properties"] >= 30]
print(big.sort_values("median_m2", ascending=False).round(0))

# 5) A vlejne lidhjet edhe brenda te njejtit shtet?
print("\nKorrelacioni brenda shtetit (shtetet me 100+ prona):")
for name, group in data.groupby("country"):
    if len(group) < 100:
        continue
    print("\n" + name)
    for factor in ["total_area", "rooms", "floor", "construction_year"]:
        count = group[factor].count()
        value = group[factor].corr(group["price"], method="spearman", min_periods=30)
        print(f"  {factor}: {value:.2f} (nga {count} prona)")