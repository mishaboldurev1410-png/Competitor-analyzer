"""
app.py — Streamlit-интерфейс для WHOIS-анализатора конкурентов.
Запуск локально: streamlit run app.py
"""

import streamlit as st
from api_client import fetch_whois
from data_processor import process
from datetime import datetime, date

# ── Настройки страницы ──────────────────────────────────────────────────
st.set_page_config(
    page_title="WHOIS Анализатор конкурентов",
    page_icon="🔍",
    layout="centered",
)

st.title("🔍 Анализатор конкурентов по домену")
st.caption("Получает публичные WHOIS-данные: владелец, регистратор, даты, серверы имён и статус.")

# ── Форма ввода ─────────────────────────────────────────────────────────
domain_input = st.text_input(
    "Введите доменное имя",
    placeholder="example.com",
    help="Можно вставить полный URL — протокол и слэши обрежутся автоматически.",
)

run = st.button("Запросить WHOIS", type="primary")

# ── Основная логика ─────────────────────────────────────────────────────
if run:
    # Зачистка ввода
    domain = (
        domain_input.strip()
        .removeprefix("https://")
        .removeprefix("http://")
        .split("/")[0]
        .strip()
    )

    if not domain:
        st.error("Введите доменное имя.")
        st.stop()

    with st.spinner(f"Запрашиваю WHOIS для «{domain}»..."):
        raw  = fetch_whois(domain)
        data = process(raw)

    if raw is None:
        st.error(
            "Не удалось получить данные. Проверьте доменное имя и повторите попытку."
        )
        st.stop()

    # ── Метрики вверху ───────────────────────────────────────────────────
    col1, col2, col3 = st.columns(3)
    col1.metric("📅 Зарегистрирован", data["registered_on"])
    col2.metric("⏳ Истекает",        data["expires_on"])
    col3.metric("🌍 Страна",          data["country"])

    st.divider()

    # ── Основная таблица ─────────────────────────────────────────────────
    st.subheader(f"🌐 {data['domain_name']}")

    rows = {
        "🏢 Владелец / организация": data["owner"],
        "📋 Регистратор":            data["registrar"],
        "📅 Дата регистрации":       data["registered_on"],
        "⏳ Дата истечения":         data["expires_on"],
        "🔄 Последнее обновление":   data["updated_on"],
        "🖥  Серверы имён":          data["name_servers"],
        "🔒 Статус домена":          data["status"],
        "🌍 Страна":                 data["country"],
    }

    for label, value in rows.items():
        col_l, col_r = st.columns([1, 2])
        col_l.markdown(f"**{label}**")
        col_r.write(value)

    st.divider()

    # ── Предупреждение об истечении ──────────────────────────────────────
    try:
        exp = datetime.strptime(data["expires_on"], "%Y-%m-%d").date()
        days = (exp - date.today()).days
        if days < 0:
            st.error(f"⚠️ Домен уже истёк ({abs(days)} дн. назад)!")
        elif days <= 90:
            st.warning(f"⚠️ Домен истекает через **{days} дн.** — возможно, конкурент закрывается.")
        else:
            st.success(f"✅ До истечения домена: **{days} дн.**")
    except (ValueError, TypeError):
        pass
