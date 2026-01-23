from dataclasses import dataclass
from typing import Dict, List, Optional

from app.domain.entities.entidades import (
    Pessoa,
    Inscricao,
    Unidade,
    Marca,
    Curso,
    Contrato,
    Canal,
    Escolaridade,
    Modalidade,
)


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
    # Lista de eventos processados: [{"event_name": "APROVADO", "timestamp": "2025-08-21T14:54:20.418Z"}, ...]
    eventos_processados: Optional[List[Dict[str, str]]] = None