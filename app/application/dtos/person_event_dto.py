from dataclasses import dataclass

from app.domain.entities.event import Event
from app.domain.entities.person import Person


@dataclass(frozen=True)
class PersonEventRow:
    pessoa: Pessoa
    inscricao: Inscricao
    unidade: Optional[Unidade]
    marca: Optional[Marca]
    curso: Optional[Curso]
    contrato: Optional[Contrato]
    canal: Optional[Canal]
    escolaridade: Optional[Escolaridade]
    modalidade: Optional[Modalidade]