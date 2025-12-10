import math
import re
from datetime import datetime, timedelta

from fastapi import HTTPException


PLATE_PATTERNS = {
    "KG": r"^(0\d|1\d|2\d|3\d|4\d|5\d|6\d|7\d)\s?[A-Z]{3}\s?\d{3}$",
    "KZ": r"^\d{3}[A-Z]{3}\d{2}$",
    "RU": r"^[A-ZА-Я]{1}\d{3}[A-ZА-Я]{2}\d{2,3}$",
    "EU": r"^[A-Z]{1,3}-\d{1,4}-[A-Z]{1,3}$",
    "TR": r"^\d{2}\s?[A-Z]{1,3}\s?\d{2,4}$",
    "CN": r"^[\u4e00-\u9fa5][A-Z][A-Z0-9]{5}$",
}


def validate_plate(plate: str) -> None:
    """Validate vehicle number against simplified country formats."""
    plate_clean = plate.replace(" ", "").upper()
    ok = any(re.match(pattern, plate_clean) for pattern in PLATE_PATTERNS.values())
    if not ok:
        raise HTTPException(status_code=422, detail="Неверный формат номера авто")


def validate_phone(phone: str) -> None:
    if not re.match(r"^\+\d{9,15}$", phone):
        raise HTTPException(status_code=422, detail="Телефон должен быть в формате E.164")


def validate_passport(passport: str) -> None:
    if not re.match(r"^[A-Z]{2}\d{7}$", passport):
        raise HTTPException(status_code=422, detail="Номер паспорта должен быть в формате ICAO AA1234567")


def assign_time_slot(desired: datetime, slot_minutes: int = 30) -> tuple[datetime, datetime]:
    """Round desired time down to nearest slot and return window."""
    minute_bucket = math.floor(desired.minute / slot_minutes) * slot_minutes
    slot_start = desired.replace(minute=0, second=0, microsecond=0) + timedelta(minutes=minute_bucket)
    slot_end = slot_start + timedelta(minutes=slot_minutes)
    return slot_start, slot_end

