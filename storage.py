import threading
from typing import Dict, List, Optional

from models import RegistrationRequest, Ticket, TicketStatus


class InMemoryStorage:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._tickets: Dict[int, Ticket] = {}
        self._next_id = 1

    def create_ticket(self, req: RegistrationRequest, slot_start, slot_end) -> Ticket:
        with self._lock:
            ticket = Ticket(
                id=self._next_id,
                status=TicketStatus.registered,
                slot_start=slot_start,
                slot_end=slot_end,
                driver_name=req.driver_name,
                phone=req.phone,
                passport=req.passport,
                vehicle_number=req.vehicle_number,
                transport_type=req.transport_type,
                border_point=req.border_point,
                passenger_count=req.passenger_count,
                country_direction=req.country_direction,
            )
            self._tickets[self._next_id] = ticket
            self._next_id += 1
            return ticket

    def get_ticket(self, ticket_id: int) -> Optional[Ticket]:
        return self._tickets.get(ticket_id)

    def list_tickets(self, status: TicketStatus | None = None) -> List[Ticket]:
        if status:
            return [t for t in self._tickets.values() if t.status == status]
        return list(self._tickets.values())

    def advance_status(self, ticket_id: int, new_status: TicketStatus) -> Optional[Ticket]:
        with self._lock:
            ticket = self._tickets.get(ticket_id)
            if not ticket:
                return None
            ticket.status = new_status
            self._tickets[ticket_id] = ticket
            return ticket


storage = InMemoryStorage()

