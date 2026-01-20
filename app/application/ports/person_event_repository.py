from abc import ABC, abstractmethod
from typing import List

from app.application.dtos.person_event_dto import PersonEventRow


class PersonEventRepository(ABC):
    @abstractmethod
    def upsert_rows(self, rows: List[PersonEventRow]) -> int:
        raise NotImplementedError
