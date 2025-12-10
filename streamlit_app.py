import base64
import json
from datetime import datetime
from typing import Any, Dict, List

import requests
import streamlit as st

API_BASE = "http://localhost:8000"


def post_json(path: str, data: Dict[str, Any]) -> Dict[str, Any]:
    resp = requests.post(f"{API_BASE}{path}", json=data, timeout=10)
    if resp.status_code >= 400:
        raise ValueError(resp.json().get("detail", resp.text))
    return resp.json()


def get_json(path: str) -> Any:
    resp = requests.get(f"{API_BASE}{path}", timeout=10)
    if resp.status_code >= 400:
        raise ValueError(resp.json().get("detail", resp.text))
    return resp.json()


def render_registration() -> None:
    st.header("Регистрация транспорта")
    with st.form("register"):
        col1, col2 = st.columns(2)
        with col1:
            driver_name = st.text_input("ФИО водителя")
            phone = st.text_input("Телефон (E.164)", value="+996")
            passport = st.text_input("Паспорт (AA1234567)")
            vehicle_number = st.text_input("Номер авто")
            passenger_count = st.number_input("Кол-во пассажиров", min_value=0, max_value=50, value=1)
        with col2:
            transport_type = st.radio("Тип транспорта", ["легковой", "грузовой", "автобус", "мотоцикл"], horizontal=True)
            border_point = st.selectbox(
                "Пункт пропуска",
                ["Чон-Капка", "Чалдовар", "Ак-Жол", "Торугарт", "Иркештам"],
            )
            country_direction = st.text_input("Страна въезда/выезда", value="KG")
            desired_arrival = st.text_input("Желаемое время (YYYY-MM-DD HH:MM)", value=datetime.utcnow().strftime("%Y-%m-%d %H:%M"))

        submitted = st.form_submit_button("Зарегистрироваться")

    if submitted:
        try:
            payload = {
                "driver_name": driver_name,
                "phone": phone,
                "passport": passport,
                "vehicle_number": vehicle_number,
                "transport_type": transport_type,
                "border_point": border_point,
                "passenger_count": passenger_count,
                "country_direction": country_direction,
                "desired_arrival": desired_arrival,
            }
            data = post_json("/register", payload)
            st.success(f"Талон создан: #{data['id']} (статус: {data['status']})")
            if data.get("qr_base64"):
                st.image(base64.b64decode(data["qr_base64"]), caption="Ваш QR-код")
            st.json(data)
        except Exception as exc:
            st.error(f"Ошибка: {exc}")


def render_queue() -> None:
    st.subheader("Активные талоны")
    try:
        tickets: List[Dict[str, Any]] = get_json("/list")
        st.dataframe(tickets, use_container_width=True)
    except Exception as exc:
        st.error(f"Не удалось загрузить список: {exc}")


def render_admin() -> None:
    st.subheader("Админ: смена статуса")
    with st.form("admin"):
        ticket_id = st.number_input("ID талона", min_value=1, value=1)
        new_status = st.selectbox(
            "Новый статус", ["registered", "active", "arrived", "finished", "expired"]
        )
        submitted = st.form_submit_button("Обновить статус")
    if submitted:
        try:
            data = post_json("/admin/advance_status", {"id": int(ticket_id), "new_status": new_status})
            st.success(f"Статус обновлен: {data}")
        except Exception as exc:
            st.error(f"Ошибка: {exc}")


def main() -> None:
    st.set_page_config(page_title="Online Border Queue", layout="wide")
    st.title("Online Queue for Border Crossing")
    st.caption("Streamlit клиент к FastAPI бэкенду. Данные в памяти.")

    render_registration()
    st.divider()
    render_queue()
    st.divider()
    render_admin()


if __name__ == "__main__":
    main()

