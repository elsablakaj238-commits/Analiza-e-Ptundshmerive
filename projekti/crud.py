"""CRUD: admini shton, lexon, ndryshon dhe fshin prona."""
import streamlit as st

from db import connect, query


def check(title, location, area, price):
    """Validimi ne server. Kthen listen e gabimeve."""
    errors = []
    if not title.strip():
        errors.append("Titulli nuk guxon të jetë bosh.")
    if not location.strip():
        errors.append("Lokacioni nuk guxon të jetë bosh.")
    if area <= 0:
        errors.append("Sipërfaqja duhet të jetë më e madhe se 0.")
    if price <= 0:
        errors.append("Çmimi duhet të jetë më i madh se 0.")
    return errors


def add_property():  # CREATE
    countries = query("SELECT id, name FROM countries ORDER BY name")
    ids = dict(zip(countries.name, countries.id.tolist()))
    with st.form("add"):
        country = st.selectbox("Shteti", list(ids))
        location = st.text_input("Lokacioni")
        title = st.text_input("Titulli")
        area = st.number_input("Sipërfaqja (m²)", value=80.0)
        rooms = st.number_input("Dhomat", 1, 20, 2)
        price = st.number_input("Çmimi (USD)", value=100000.0)
        sent = st.form_submit_button("➕ Shto pronën")
    if not sent:
        return
    errors = check(title, location, area, price)
    if errors:
        st.error(" ".join(errors))
        return
    with connect() as conn:
        location_id = conn.execute(
            "INSERT INTO locations (country_id, name) VALUES (%s, %s) "
            "ON CONFLICT (country_id, name) DO UPDATE SET name = EXCLUDED.name RETURNING id",
            (ids[country], location.strip()),
        ).fetchone()[0]
        new_id = conn.execute(
            "INSERT INTO properties (location_id, title, total_area, rooms, price_usd) "
            "VALUES (%s, %s, %s, %s, %s) RETURNING id",
            (location_id, title.strip(), area, rooms, price),
        ).fetchone()[0]
    st.success(f"Prona u shtua me ID {new_id}.")


def edit_property():  # READ, UPDATE, DELETE
    number = st.number_input("ID e pronës", min_value=1, step=1)
    found = query(
        "SELECT title, total_area::float AS area, price_usd::float AS price "
        "FROM properties WHERE id = %s", (number,))
    if found.empty:
        st.info("Nuk ka pronë me këtë ID.")
        return
    row = found.iloc[0]
    with st.form(f"edit{number}"):
        title = st.text_input("Titulli", row.title)
        area = st.number_input("Sipërfaqja (m²)", value=float(row.area))
        price = st.number_input("Çmimi (USD)", value=float(row.price))
        save = st.form_submit_button("💾 Ruaj ndryshimet")
    if save:
        errors = check(title, "-", area, price)
        if errors:
            st.error(" ".join(errors))
        else:
            with connect() as conn:
                conn.execute(
                    "UPDATE properties SET title = %s, total_area = %s, price_usd = %s "
                    "WHERE id = %s", (title.strip(), area, price, number))
            st.success("Ndryshimet u ruajtën.")

    sure = st.checkbox("Jam i sigurt që dua ta fshij", key=f"sure{number}")
    if st.button("🗑️ Fshij pronën", disabled=not sure):
        with connect() as conn:
            conn.execute("DELETE FROM properties WHERE id = %s", (number,))
        st.success("Prona u fshi.")


def manage_page():
    if st.session_state.get("role") != "admin":  # autorizimi
        st.error("Vetëm administratori ka qasje.")
        return
    st.title("🛠️ Menaxho pronat")
    latest = query("SELECT id, title, total_area, price_usd FROM properties ORDER BY id DESC LIMIT 20")
    tab_add, tab_edit, tab_list = st.tabs(["➕ Shto", "✏️ Ndrysho / Fshij", "📋 20 të fundit"])
    with tab_add:
        add_property()
    with tab_edit:
        edit_property()
    with tab_list:
        st.dataframe(latest)
