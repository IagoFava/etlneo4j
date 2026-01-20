from dataclasses import dataclass

from app.domain.services.validators import require_non_empty


@dataclass(frozen=True)
class Event:
    event_id: str
    event_name: str
    timestamp: str
    bk: str
    marca: str
    canal: str
    unidade: str
    contrato_id: str
    link_contrato: str
    curso_inscricao: str
    modalidade: str
    tipo_curso: str
    escolaridade: str
    id_origem: str
    custom_json: str

    def __post_init__(self) -> None:
        require_non_empty(self.event_id, "event_id")
        require_non_empty(self.event_name, "event_name")
