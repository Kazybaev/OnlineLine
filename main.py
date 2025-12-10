"""
Streamlit-only приложение: backend + UI в одном файле.
Данные хранятся в памяти в пределах сессии процесса.
"""

import base64
import hmac
import io
import json
import math
import re
from datetime import datetime, timedelta
from hashlib import sha256
from typing import Any, Dict, List, Optional, Tuple

import qrcode
from PIL import Image
import streamlit as st


# ----------------------------
# In-memory state
# ----------------------------
if "tickets" not in st.session_state:
    st.session_state.tickets: List[Dict[str, Any]] = []
if "next_id" not in st.session_state:
    st.session_state.next_id: int = 1


# ----------------------------
# Helpers and validation
# ----------------------------
SECRET_KEY = b"super-secret-key-change-me"
PLATE_HINT = "Пример: 01ABC123 (KG), 777ABC77 (RU), 34 ABC 1234 (TR)"
PLATE_PATTERNS = {
    "KG": r"^(0\d|1\d|2\d|3\d|4\d|5\d|6\d|7\d)\s?[A-Z]{3}\s?\d{3}$",
    "KZ": r"^\d{3}[A-Z]{3}\d{2}$",
    "RU": r"^[A-ZА-Я]{1}\d{3}[A-ZА-Я]{2}\d{2,3}$",
    "EU": r"^[A-Z]{1,3}-\d{1,4}-[A-Z]{1,3}$",
    "TR": r"^\d{2}\s?[A-Z]{1,3}\s?\d{2,4}$",
    "CN": r"^[\u4e00-\u9fa5][A-Z][A-Z0-9]{5}$",
}


def validate_plate(plate: str) -> None:
    clean = plate.replace(" ", "").upper()
    if not any(re.match(pat, clean) for pat in PLATE_PATTERNS.values()):
        raise ValueError("Неверный формат номера авто. " + PLATE_HINT)


def validate_phone(phone: str) -> None:
    if not re.match(r"^\+\d{9,15}$", phone):
        raise ValueError("Телефон должен быть в формате E.164 (+996..., +7..., ...).")


def assign_slot(desired: datetime, slot_minutes: int = 30) -> Tuple[datetime, datetime]:
    bucket = math.floor(desired.minute / slot_minutes) * slot_minutes
    start = desired.replace(minute=0, second=0, microsecond=0) + timedelta(minutes=bucket)
    end = start + timedelta(minutes=slot_minutes)
    return start, end


def sign_payload(data: dict) -> dict:
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    signature = hmac.new(SECRET_KEY, payload.encode("utf-8"), sha256).hexdigest()
    return {"data": data, "signature": signature}


def create_qr_base64(envelope: dict) -> str:
    data = envelope["data"]
    signature = envelope["signature"]
    pretty_text = (
        f"Талон #{data['id']}\n"
        f"Авто: {data['vehicle']}\n"
        f"Пункт: {data['border']}\n"
        f"Окно: {data['window_start']} — {data['window_end']}\n"
        f"Статус: {data['status']}\n"
        f"Подпись: {signature}"
    )
    qr = qrcode.QRCode(box_size=6, border=2)
    qr.add_data(pretty_text)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode("utf-8")


# ----------------------------
# Ticket creation
# ----------------------------
def create_ticket(
    driver: str,
    phone: str,
    vehicle: str,
    transport_type: str,
    border_point: str,
    passengers: int,
    country_dir: str,
    desired_arrival: datetime,
    driver_photo: Optional[bytes],
    vehicle_photo: Optional[bytes],
) -> Dict[str, Any]:
    validate_plate(vehicle)
    validate_phone(phone)

    slot_start, slot_end = assign_slot(desired_arrival)
    ticket_id = st.session_state.next_id
    st.session_state.next_id += 1

    base_payload = {
        "id": ticket_id,
        "vehicle": vehicle,
        "border": border_point,
        "window_start": slot_start.isoformat(),
        "window_end": slot_end.isoformat(),
        "status": "registered",
    }
    envelope = sign_payload(base_payload)
    qr_b64 = create_qr_base64(envelope)

    ticket = {
        **base_payload,
        "driver": driver,
        "phone": phone,
        "transport_type": transport_type,
        "passengers": passengers,
        "country_direction": country_dir,
        "qr_base64": qr_b64,
        "driver_photo": base64.b64encode(driver_photo).decode() if driver_photo else None,
        "vehicle_photo": base64.b64encode(vehicle_photo).decode() if vehicle_photo else None,
    }
    st.session_state.tickets.append(ticket)
    return ticket


# ----------------------------
# UI
# ----------------------------
def render_registration() -> None:
    st.header("Регистрация транспорта")
    st.caption(f"Формат номера: {PLATE_HINT}")
    with st.form("register"):
        col1, col2 = st.columns(2)
        with col1:
            driver = st.text_input("ФИО водителя")
            phone = st.text_input("Телефон (E.164)", value="+996")
            vehicle = st.text_input("Номер авто")
            passengers = st.number_input("Кол-во пассажиров", min_value=0, max_value=50, value=1)
            transport_type = st.radio(
                "Тип транспорта", ["легковой", "грузовой", "автобус", "мотоцикл"], horizontal=True
            )
        with col2:
            border_point = st.selectbox(
                "Пункт пропуска",
                ["Чон-Капка", "Чалдовар", "Ак-Жол", "Торугарт", "Иркештам"],
            )
            country_dir = st.text_input("Страна въезда/выезда", value="KG")
            desired_text = st.text_input(
                "Желаемое время (YYYY-MM-DD HH:MM)",
                value=datetime.utcnow().strftime("%Y-%m-%d %H:%M"),
            )
            driver_photo = st.file_uploader("Фото водителя (опционально)", type=["png", "jpg", "jpeg"])
            vehicle_photo = st.file_uploader("Фото транспорта (опционально)", type=["png", "jpg", "jpeg"])

        submitted = st.form_submit_button("Зарегистрироваться")

    if submitted:
        try:
            desired_dt = datetime.strptime(desired_text, "%Y-%m-%d %H:%M")
            ticket = create_ticket(
                driver=driver,
                phone=phone,
                vehicle=vehicle,
                transport_type=transport_type,
                border_point=border_point,
                passengers=passengers,
                country_dir=country_dir,
                desired_arrival=desired_dt,
                driver_photo=driver_photo.read() if driver_photo else None,
                vehicle_photo=vehicle_photo.read() if vehicle_photo else None,
            )
            st.success(f"Талон создан: #{ticket['id']} | Окно: {ticket['window_start']} - {ticket['window_end']}")
            st.image(base64.b64decode(ticket["qr_base64"]), caption="Ваш QR-код")
            with st.expander("Детали талона"):
                st.json(ticket)
        except Exception as exc:
            st.error(f"Ошибка: {exc}")


def render_queue() -> None:
    st.subheader("Очередь (in-memory)")
    if not st.session_state.tickets:
        st.info("Еще нет зарегистрированных талонов.")
        return
    table = [
        {
            "ID": t["id"],
            "Водитель": t["driver"],
            "Номер": t["vehicle"],
            "Тип": t["transport_type"],
            "Пункт": t["border"],
            "Окно": f"{t['window_start']} — {t['window_end']}",
            "Статус": t["status"],
        }
        for t in st.session_state.tickets
    ]
    st.dataframe(table, use_container_width=True)


def render_photos() -> None:
    st.subheader("Фото (если прикреплены)")
    items = [t for t in st.session_state.tickets if t.get("driver_photo") or t.get("vehicle_photo")]
    if not items:
        st.caption("Пока нет фото.")
        return
    for t in items:
        st.markdown(f"**Талон #{t['id']} — {t['vehicle']}**")
        cols = st.columns(2)
        with cols[0]:
            if t.get("driver_photo"):
                st.image(base64.b64decode(t["driver_photo"]), caption="Водитель", width=240)
        with cols[1]:
            if t.get("vehicle_photo"):
                st.image(base64.b64decode(t["vehicle_photo"]), caption="Транспорт", width=240)
        st.divider()


def main() -> None:
    st.set_page_config(page_title="Online Border Queue", layout="wide")
    st.title("Online Queue for Border Crossing")
    st.caption("Всё в одном Streamlit. Данные хранятся в памяти процесса.")

    render_registration()
    st.divider()
    render_queue()
    st.divider()
    render_photos()


if __name__ == "__main__":
    main()

