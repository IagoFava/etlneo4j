from dataclasses import dataclass

from app.domain.services.validators import require_non_empty


@dataclass(frozen=True)
class Person:
    cogna_id: str
    name: str
    surname: str
    birthday: str
    email: str
    cpf: str
    phone: str

    def __post_init__(self) -> None:
        require_non_empty(self.cogna_id, "cogna_id")
