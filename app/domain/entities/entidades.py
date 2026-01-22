from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple


# ----------------------------
# Helpers
# ----------------------------

def require_non_empty(value: Any, field_name: str) -> None:
    if value is None:
        raise ValueError(f"{field_name} must not be None")
    if isinstance(value, str) and value.strip() == "":
        raise ValueError(f"{field_name} must not be empty")


def is_missing(value: Any) -> bool:
    """Treat None and empty-string as missing. (False/0 are NOT missing.)"""
    return value is None or (isinstance(value, str) and value.strip() == "")


def parse_bool_01(value: Any) -> Optional[bool]:
    """
    Accepts: True/False, 1/0, "1"/"0", "true"/"false".
    Returns None if missing/unknown.
    """
    if is_missing(value):
        return None
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(int(value))
    if isinstance(value, str):
        v = value.strip().lower()
        if v in {"1", "true", "t", "yes", "y"}:
            return True
        if v in {"0", "false", "f", "no", "n"}:
            return False
    return None


def parse_int(value: Any) -> Optional[int]:
    if is_missing(value):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        v = value.strip()
        if v.isdigit():
            return int(v)
    return None


def get_in(obj: Dict[str, Any], path: Tuple[Any, ...], default: Any = None) -> Any:
    cur: Any = obj
    for key in path:
        if isinstance(key, int):
            if not isinstance(cur, list) or key >= len(cur):
                return default
            cur = cur[key]
        else:
            if not isinstance(cur, dict) or key not in cur:
                return default
            cur = cur[key]
    return cur


def merge_prefer_non_missing(primary: Dict[str, Any], fallback: Dict[str, Any]) -> Dict[str, Any]:
    """
    Returns a dict where:
      - primary[key] wins if it is NOT missing
      - otherwise fallback[key]
    Includes keys from both.
    """
    out: Dict[str, Any] = dict(fallback) if fallback else {}
    for k, v in (primary or {}).items():
        if not is_missing(v):
            out[k] = v
        elif k not in out:
            out[k] = v
    return out


def normalize_event_name(name: Any) -> Optional[str]:
    if is_missing(name):
        return None
    return str(name).strip().upper()


# ----------------------------
# ENTIDADES
# ----------------------------

@dataclass(frozen=True)
class Pessoa:
    cogna_id: str
    name: str
    surname: str
    birthday: str
    email: str
    cpf: str
    phone: str

    # extras úteis (ainda “PESSOA”)
    language: Optional[str] = None
    sms_optin: Optional[bool] = None
    gdpr_optin: Optional[bool] = None
    email_optin: Optional[bool] = None
    whatsapp_optin: Optional[bool] = None
    cep: Optional[str] = None
    bairro: Optional[str] = None
    cidade: Optional[str] = None
    estado: Optional[str] = None
    numero_end: Optional[str] = None

    def __post_init__(self) -> None:
        require_non_empty(self.cogna_id, "cogna_id")
        require_non_empty(self.email, "email")


@dataclass(frozen=True)
class Inscricao:
    """
    Associa a PESSOA por status: INSCRITO / APROVADO / MATRICULADO / ACEITE_CONTRATO.
    """
    bk: str
    pessoa_cogna_id: str

    sistema: Optional[str] = None
    id_oferta: Optional[str] = None
    tipo_ingresso: Optional[str] = None
    insc_ciclo: Optional[str] = None
    periodo_captacao: Optional[str] = None

    # timestamps (quando houver)
    dt_inscrito: Optional[str] = None
    dt_aprovado: Optional[str] = None
    dt_matricula: Optional[str] = None
    dt_aceite_contrato: Optional[str] = None  # pode não existir no payload

    # flags (quando houver)
    fl_inscrito: Optional[bool] = None
    fl_aprovado: Optional[bool] = None
    fl_matriculado: Optional[bool] = None

    # status funil / ciclo de vida
    status_ciclo_de_vida: Optional[str] = None
    status_step_do_funil: Optional[str] = None
    top_match_percentage: Optional[str] = None

    # último evento recebido
    latest_event_name: Optional[str] = None
    latest_event_timestamp: Optional[str] = None

    def __post_init__(self) -> None:
        require_non_empty(self.bk, "bk")
        require_non_empty(self.pessoa_cogna_id, "pessoa_cogna_id")


@dataclass(frozen=True)
class Unidade:
    inscricao_bk: str
    id_unidade: str
    nome_unidade: Optional[str] = None
    cep_unidade: Optional[str] = None

    def __post_init__(self) -> None:
        require_non_empty(self.inscricao_bk, "inscricao_bk")
        require_non_empty(self.id_unidade, "id_unidade")


@dataclass(frozen=True)
class Marca:
    inscricao_bk: str
    nome: str

    def __post_init__(self) -> None:
        require_non_empty(self.inscricao_bk, "inscricao_bk")
        require_non_empty(self.nome, "nome")


@dataclass(frozen=True)
class Curso:
    inscricao_bk: str
    nome: str

    area_conhecimento: Optional[str] = None
    tipo_curso: Optional[str] = None
    id_produto: Optional[str] = None
    name_produto: Optional[str] = None
    top_course: Optional[str] = None
    all_courses: Optional[str] = None
    curso_interesse: Optional[str] = None
    curso_matricula: Optional[str] = None

    def __post_init__(self) -> None:
        require_non_empty(self.inscricao_bk, "inscricao_bk")
        require_non_empty(self.nome, "nome")


@dataclass(frozen=True)
class Contrato:
    inscricao_bk: str

    link_contrato: Optional[str] = None
    status_contrato: Optional[str] = None
    link_checkout: Optional[str] = None

    # pagamento
    metodo_pagamento: Optional[str] = None
    amount: Optional[str] = None
    valor_matricula: Optional[int] = None
    valor_mensalidade: Optional[int] = None
    status_pagamento: Optional[str] = None

    # cliente / origem do cliente
    customer_id: Optional[str] = None
    customer_from: Optional[str] = None
    link_area_do_candidato: Optional[str] = None

    def __post_init__(self) -> None:
        require_non_empty(self.inscricao_bk, "inscricao_bk")


@dataclass(frozen=True)
class Canal:
    inscricao_bk: str

    origem: Optional[Any] = None
    chave_canal_vendas: Optional[Any] = None
    channel_id: Optional[str] = None
    channel_name: Optional[str] = None

    # tracking / grupos
    group_campaignid: Optional[str] = None
    client_id: Optional[str] = None
    group_id: Optional[str] = None
    group_name: Optional[str] = None
    group_type: Optional[str] = None
    grupo_nome: Optional[str] = None
    grupo_whatsapp: Optional[str] = None

    # seller
    seller_id: Optional[str] = None
    seller_name: Optional[str] = None
    seller_email: Optional[str] = None
    seller_cellphone: Optional[str] = None

    # contato do cliente
    customer_phone: Optional[str] = None

    def __post_init__(self) -> None:
        require_non_empty(self.inscricao_bk, "inscricao_bk")


@dataclass(frozen=True)
class Escolaridade:
    curso_nome: str

    nivel_academico: Optional[str] = None
    escolaridade: Optional[str] = None
    ano_ensino_medio: Optional[int] = None
    nota_enem: Optional[bool] = None

    def __post_init__(self) -> None:
        require_non_empty(self.curso_nome, "curso_nome")


@dataclass(frozen=True)
class Modalidade:
    curso_nome: str

    modalidade: Optional[str] = None
    sub_modalidade: Optional[str] = None
    modalidade_comercial: Optional[str] = None
    interesse_modalidade: Optional[str] = None

    def __post_init__(self) -> None:
        require_non_empty(self.curso_nome, "curso_nome")


@dataclass(frozen=True)
class EntidadesExtraidas:
    pessoa: Pessoa
    inscricao: Inscricao
    unidade: Optional[Unidade]
    marca: Optional[Marca]
    curso: Optional[Curso]
    contrato: Optional[Contrato]
    canal: Optional[Canal]
    escolaridade: Optional[Escolaridade]
    modalidade: Optional[Modalidade]