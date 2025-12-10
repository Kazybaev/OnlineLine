import io
from datetime import datetime
from typing import List, Dict, Any

import qrcode
from PIL import Image
import streamlit as st


def init_state() -> None:
    """Initialize in-memory storage for the queue and ticket counter."""
    if "queue" not in st.session_state:
        st.session_state.queue: List[Dict[str, Any]] = []
    if "next_ticket" not in st.session_state:
        st.session_state.next_ticket: int = 1
    if "last_qr" not in st.session_state:
        st.session_state.last_qr: Image.Image | None = None


def build_qr(ticket: int, plate: str, border: str, arrival: str) -> Image.Image:
    """Generate a QR code image with key registration data."""
    payload = (
        f"Ticket: {ticket}\n"
        f"Plate: {plate}\n"
        f"Border: {border}\n"
        f"Arrival: {arrival}"
    )
    qr = qrcode.QRCode(box_size=8, border=2)
    qr.add_data(payload)
    qr.make(fit=True)
    return qr.make_image(fill_color="black", back_color="white")


def add_registration(
    driver: str, plate: str, transport_type: str, border: str, arrival: str
) -> Dict[str, Any]:
    """Create a registration entry, generate QR, and update session state."""
    ticket = st.session_state.next_ticket
    st.session_state.next_ticket += 1

    entry = {
        "Номер талона": ticket,
        "Водитель": driver,
        "Машина": plate,
        "Тип транспорта": transport_type,
        "Граница": border,
        "Время прибытия": arrival,
    }
    st.session_state.queue.append(entry)

    st.session_state.last_qr = build_qr(ticket, plate, border, arrival)
    return entry


def main() -> None:
    st.set_page_config(page_title="Онлайн-очередь на границе", layout="wide")
    init_state()

    st.title("Онлайн-очередь на границе")
    st.caption("Регистрация транспорта и получение QR-кода без базы данных.")

    with st.form("registration_form", clear_on_submit=False):
        st.subheader("Регистрация транспорта")

        col1, col2 = st.columns(2)
        with col1:
            driver = st.text_input("Имя водителя")
            plate = st.text_input("Номер машины")
            transport_type = st.radio(
                "Тип транспорта", ["Легковой", "Грузовой", "Автобус"], horizontal=True
            )
        with col2:
            border = st.selectbox("Выбор границы", ["Кордай", "Торугарт", "Чуй"])
            arrival_input = st.text_input(
                "Желаемое время прибытия (формат: YYYY-MM-DD HH:MM)",
                placeholder="2025-12-10 14:30",
            )

        submitted = st.form_submit_button("Зарегистрироваться")

    if submitted:
        if not (driver and plate and arrival_input):
            st.error("Пожалуйста, заполните все поля.")
        else:
            try:
                arrival_dt = datetime.strptime(arrival_input, "%Y-%m-%d %H:%M")
                arrival_str = arrival_dt.strftime("%Y-%m-%d %H:%M")
                entry = add_registration(driver, plate, transport_type, border, arrival_str)
                st.success(
                    f"Транспорт зарегистрирован. Номер талона: {entry['Номер талона']}."
                )
            except ValueError:
                st.error("Неверный формат даты/времени. Используйте YYYY-MM-DD HH:MM.")

    st.divider()
    st.subheader("Очередь")
    if st.session_state.queue:
        st.dataframe(st.session_state.queue, use_container_width=True)
    else:
        st.info("Очередь пока пуста. Зарегистрируйте первый транспорт.")

    st.divider()
    st.subheader("Ваш QR-код")
    if st.session_state.last_qr:
        buffer = io.BytesIO()
        st.session_state.last_qr.save(buffer, format="PNG")
        st.image(buffer.getvalue(), caption="Покажите этот QR на пункте пропуска.")
    else:
        st.caption("QR-код появится после регистрации транспорта.")


if __name__ == "__main__":
    main()

