"""Faqja e aplikacionit: login, filtra, foto dhe grafike."""
from html import escape

import streamlit as st

from crud import manage_page
from db import check_password, query
from predict import prediction_tab

st.set_page_config(page_title="Analiza e patundshmërive", page_icon="🏠", layout="wide")

STYLE = """<style>
.hero{height:260px;border-radius:20px;background-size:cover;background-position:center;
 display:flex;align-items:flex-end;padding:28px;color:#fff;margin-bottom:20px}
.hero h1{color:#fff;margin:0;padding:0}
.card{border-radius:16px;padding:20px;color:#fff;animation:up .7s ease;
 background:linear-gradient(135deg,#0f2a6b,#2563eb)}
.card b{display:block;font-size:30px}
.row{display:flex;align-items:center;gap:12px;margin:10px 0}
.row span{width:110px}
.track{flex:1;background:#e8eefc;border-radius:10px;overflow:hidden}
.fill{height:24px;border-radius:10px;background:linear-gradient(90deg,#1d4ed8,#22d3ee)}
.home{background:#fff;color:#111827;border-radius:22px;overflow:hidden;margin-bottom:22px;
 box-shadow:0 4px 18px #0f2a6b1f;transition:transform .25s,box-shadow .25s;animation:up .7s ease}
.home:hover{transform:translateY(-8px);box-shadow:0 18px 40px #0f2a6b40}
.photo{height:210px;background-size:cover;background-position:center;position:relative}
.price{position:absolute;left:12px;bottom:12px;background:#0f2a6be6;color:#fff;
 padding:6px 14px;border-radius:30px;font-weight:700;font-size:18px}
.info{padding:14px 16px}
.name{font-weight:600;min-height:50px}
.chip{display:inline-block;background:#e8eefc;border-radius:20px;padding:3px 12px;margin:8px 6px 8px 0}
[data-testid="stAppDeployButton"]{display:none}
@keyframes up{from{opacity:0;transform:translateY(20px)}to{opacity:1;transform:none}}
</style>"""


def show(html):
    st.markdown(html, unsafe_allow_html=True)


def safe_url(url):
    """Lejon vetem linqe https dhe i ben te sigurta per HTML."""
    if isinstance(url, str) and url.startswith("https://") and "'" not in url:
        return escape(url)
    return ""


def bars(series, label, key):
    """Grafik me shirita qe mbushen me animacion."""
    top = series.max()
    name = f"grow{abs(hash(key))}"  # animacion i ri per cdo filter
    html = f"<style>@keyframes {name}{{from{{width:0}}}}</style>"
    for index, amount in series.items():
        html += (
            f"<div class='row'><span>{escape(label(index))}</span><div class='track'>"
            f"<div class='fill' style='width:{amount / top * 100:.0f}%;"
            f"animation:{name} 1.4s ease'></div></div><b>${amount:,.0f}</b></div>"
        )
    show(html)


def gallery(data):
    """Kartat e pronave me foto, ne fund te faqes."""
    st.subheader("📸 Pronat e disponueshme")
    count = st.select_slider("Sa prona të shfaqen", [6, 12, 24], value=6)
    columns = st.columns(3)
    for i, home in enumerate(data.head(count).itertuples()):
        image, link = safe_url(home.image_url), safe_url(home.url)
        # nese fotoja nuk hapet, mbetet sfondi me ngjyre
        photo = f"url('{image}')," if image else ""
        price_m2 = home.cmimi / home.siperfaqja
        more = f"<br><a href='{link}' target='_blank'>Shiko shpalljen →</a>" if link else ""
        with columns[i % 3]:
            show(
                f"<div class='home'><div class='photo' style=\"background-image:{photo}"
                f"linear-gradient(135deg,#93c5fd,#1d4ed8)\">"
                f"<span class='price'>${home.cmimi:,.0f}</span></div>"
                f"<div class='info'><div class='name'>{escape(home.title)}</div>"
                f"<span class='chip'>📐 {home.siperfaqja:,.0f} m²</span>"
                f"<span class='chip'>${price_m2:,.0f}/m²</span>{more}</div></div>"
            )


def login():
    _, middle, _ = st.columns([1, 1.2, 1])
    with middle:
        st.title("🏠 Mirë se vini")
        with st.form("login"):
            username = st.text_input("Përdoruesi")
            password = st.text_input("Fjalëkalimi", type="password")
            sent = st.form_submit_button("Kyçu", type="primary")
        if sent:
            found = query("SELECT password_hash, role FROM users WHERE username = %s", (username,))
            if not found.empty and check_password(password, found.password_hash[0]):
                st.session_state.user = username
                st.session_state.role = found.role[0]
                st.rerun()
            else:
                st.error("Përdoruesi ose fjalëkalimi është gabim.")


def dashboard():
    countries = query("SELECT name FROM countries ORDER BY name")["name"].tolist()
    start = countries.index("Greece") if "Greece" in countries else 0
    country = st.sidebar.selectbox("🌍 Shteti", countries, index=start)
    low, high = st.sidebar.slider("📐 Sipërfaqja (m²)", 0, 500, (0, 500))
    if high == 500:
        high = 1_000_000  # 500 do te thote "500 e me shume"

    data = query(
        "SELECT p.title, l.name AS lokacioni, p.rooms, p.total_area::float AS siperfaqja, "
        "p.price_usd::float AS cmimi, p.image_url, p.url "
        "FROM properties p "
        "JOIN locations l ON l.id = p.location_id "
        "JOIN countries c ON c.id = l.country_id "
        "WHERE c.name = %s AND p.total_area BETWEEN %s AND %s "
        "ORDER BY p.price_usd",
        (country, low, high),
    )
    if data.empty:
        st.info("Nuk ka prona për këta filtra.")
        return

    photos = [u for u in data.image_url.map(safe_url) if u]
    photo = f"url('{photos[len(photos) // 2]}')," if photos else ""
    show(
        f"<div class='hero' style=\"background-image:linear-gradient(transparent,#000b),"
        f"{photo}linear-gradient(#1d4ed8,#1d4ed8)\"><h1>Patundshmëritë: {escape(country)}</h1></div>"
    )

    cards = [
        ("🏘️ Numri i pronave", f"{len(data):,}"),
        ("💰 Çmimi median", f"${data.cmimi.median():,.0f}"),
        ("📏 Çmimi median për m²", f"${(data.cmimi / data.siperfaqja).median():,.0f}"),
    ]
    for column, (title, number) in zip(st.columns(3), cards):
        with column:
            show(f"<div class='card'>{title}<b>{number}</b></div>")

    tab_charts, tab_table, tab_predict = st.tabs(["📊 Grafikët", "📋 Tabela", "🔮 Parashikimi"])

    with tab_charts:
        st.subheader("Çmimi median sipas numrit të dhomave")
        rooms = data.dropna(subset=["rooms"]).groupby("rooms")["cmimi"].median()
        if not rooms.empty:
            bars(rooms, lambda r: f"{r:.0f} dhoma", (country, low, high))

    with tab_table:
        st.dataframe(data.drop(columns=["image_url", "url"]))

    with tab_predict:
        prediction_tab()

    gallery(data)

    if st.session_state.role == "admin":
        with st.expander("Historia e importimeve (vetëm admin)"):
            st.dataframe(query(
                "SELECT file_name, imported_at, rows_total, rows_accepted, rows_rejected "
                "FROM imports ORDER BY imported_at DESC"
            ))


show(STYLE)
try:
    if "user" not in st.session_state:
        login()
    else:
        if st.sidebar.button("Dil"):
            st.session_state.clear()
            st.rerun()
        pages = ["📊 Analiza"]
        if st.session_state.role == "admin":
            pages.append("🛠️ Menaxho pronat")
        if st.sidebar.radio("Faqja", pages) == "📊 Analiza":
            dashboard()
        else:
            manage_page()
except Exception as error:
    print(error)  # detajet shfaqen vetem ne terminal
    st.error("Ndodhi një gabim. Kontrollo terminalin.")
