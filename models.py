from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, validator

from utils import validate_plate, validate_phone, validate_passport


class TicketStatus(str, Enum):
    registered = "registered"
    active = "active"
    arrived = "arrived"
    finished = "finished"
    expired = "expired"


class TransportType(str, Enum):
    car = "легковой"
    truck = "грузовой"
    bus = "автобус"
    moto = "мотоцикл"


class BorderPoint(str, Enum):
    chon_kapka = "Чон-Капка"
    chaldovar = "Чалдовар"
    ak_jol = "Ак-Жол"
    torugart = "Торугарт"
    irkeshtam = "Иркештам"


class RegistrationRequest(BaseModel):
    driver_name: str = Field(..., example="Иванов Иван")
    phone: str = Field(..., example="+996555123456")
    passport: str = Field(..., example="AB1234567")
    vehicle_number: str = Field(..., example="B1234ABC")
    transport_type: TransportType
    border_point: BorderPoint
    passenger_count: int = Field(..., ge=0, le=50)
    country_direction: str = Field(..., description="Страна въезда/выезда")
    desired_arrival: datetime

    @validator("vehicle_number")
    def _check_plate(cls, v: str) -> str:
        validate_plate(v)
        return v

    @validator("phone")
    def _check_phone(cls, v: str) -> str:
        validate_phone(v)
        return v

    @validator("passport")
    def _check_passport(cls, v: str) -> str:
        validate_passport(v)
        return v


class Ticket(BaseModel):
    id: int
    status: TicketStatus
    slot_start: datetime
    slot_end: datetime
    driver_name: str
    phone: str
    passport: str
    vehicle_number: str
    transport_type: TransportType
    border_point: BorderPoint
    passenger_count: int
    country_direction: str

    def to_dict(self) -> dict:
        return self.dict()

    def qr_payload(self) -> dict:
        return {
            "id": self.id,
            "vehicle": self.vehicle_number,
            "border": self.border_point,
            "window_start": self.slot_start.isoformat(),
            "window_end": self.slot_end.isoformat(),
            "status": self.status,
        }


class TicketResponse(Ticket):
    qr_base64: Optional[str] = None


class TicketStatusResponse(BaseModel):
    id: int
    status: TicketStatus
    window: tuple[datetime, datetime]


class VerifyQrRequest(BaseModel):
    qr_json: str


class AdvanceStatusRequest(BaseModel):
    id: int
    new_status: TicketStatus

