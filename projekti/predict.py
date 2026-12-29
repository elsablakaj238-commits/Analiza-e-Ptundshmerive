"""Skeda e parashikimit ne faqe."""
import pandas as pd
import streamlit as st

from db import connect, query
from model import FEATURES, train


@st.cache_resource(show_spinner="Duke trajnuar modelin...")
def trained_model():
    data = query(
        "SELECT c.name AS country, p.total_area::float AS total_area, "
        "p.rooms::float AS rooms, p.price_usd::float AS price "
        "FROM properties p JOIN locations l ON l.id = p.location_id "
        "JOIN countries c ON c.id = l.country_id ORDER BY p.id"
    )
    counts = data.country.value_counts()
    return (*train(data), counts)


def prediction_tab():
    model, best, results, counts = trained_model()
    country = st.selectbox("Shteti i pronës", sorted(counts.index))
    area = st.number_input("Sipërfaqja (m²)", 10, 1000, 80)
    rooms = st.number_input("Dhomat", 1, 9, 2)

    if st.button("🔮 Parashiko çmimin", type="primary"):
        row = pd.DataFrame([[country, float(area), float(rooms)]], columns=FEATURES)
        price = float(model.predict(row)[0])
        st.success(f"Çmimi i vlerësuar: ${price:,.0f}")
        if counts[country] < 30:
            st.warning("Ka pak të dhëna për këtë shtet, vlerësimi është i pasigurt.")
        with connect() as conn:
            conn.execute(
                "INSERT INTO predictions (user_id, country_id, total_area, rooms, predicted_price) "
                "SELECT u.id, c.id, %s, %s, %s FROM users u, countries c "
                "WHERE u.username = %s AND c.name = %s",
                (area, rooms, round(price, 2), st.session_state.user, country),
            )

    st.caption(f"Modeli i zgjedhur: {best}. Testimi në 20% të të dhënave:")
    st.dataframe(pd.DataFrame(results).T)
