from dataclasses import dataclass

from app.domain.entities.event import Event
from app.domain.entities.person import Person


@dataclass(frozen=True)
class PersonEventRow:
    person: Person
    event: Event
