import hashlib
import json
from typing import Any, Dict, List

from app.application.dtos.person_event_dto import PersonEventRow
from app.domain.entities.event import Event
from app.domain.entities.person import Person


def _get(source: Dict[str, Any], path: str, default=None):
    cur: Any = source
    for part in path.split("."):
        if not isinstance(cur, dict) or part not in cur:
            return default
        cur = cur[part]
    return cur


def _normalize_str(value: Any) -> str:
    if value is None:
        return ""
    return str(value).strip()


def _normalize_event_name(value: Any) -> str:
    return _normalize_str(value).lower()


def _event_id(cogna_id: str, event_name: str, bk: str, timestamp: str) -> str:
    if bk:
        base = f"{cogna_id}|{event_name}|{bk}"
    else:
        base = f"{cogna_id}|{event_name}|{timestamp}"
    return hashlib.sha256(base.encode("utf-8")).hexdigest()[:24]


class PayloadTransformer:
    def transform(self, payload: Dict[str, Any]) -> List[PersonEventRow]:
        users = _get(payload, "data.messageData.users", default=[]) or []
        rows: List[PersonEventRow] = []

        for user in users:
            cogna_id = _normalize_str(_get(user, "identifiers.custom.cogna_id", ""))
            if not cogna_id:
                continue

            person = Person(
                cogna_id=cogna_id,
                name=_normalize_str(_get(user, "attributes.name", "")),
                surname=_normalize_str(_get(user, "attributes.surname", "")),
                birthday=_normalize_str(_get(user, "attributes.birthday", "")),
                email=_normalize_str(_get(user, "identifiers.email", "")),
                cpf=_normalize_str(_get(user, "identifiers.custom.cpf", "")),
                phone=_normalize_str(_get(user, "identifiers.phone_number", ""))
                or _normalize_str(_get(user, "attributes.phone_number", "")),
            )

            events = user.get("events", []) or []
            for ev in events:
                timestamp = _normalize_str(ev.get("timestamp", ""))
                event_name = _normalize_event_name(ev.get("event_name", ""))
                custom = _get(ev, "event_params.custom", default={}) or {}
                bk = _normalize_str(custom.get("bk", ""))

                event = Event(
                    event_id=_event_id(cogna_id, event_name, bk, timestamp),
                    event_name=event_name,
                    timestamp=timestamp,
                    bk=bk,
                    marca=_normalize_str(custom.get("marca", "")),
                    canal=_normalize_str(custom.get("channel_name", ""))
                    or _normalize_str(custom.get("chave_canal_vendas", ""))
                    or _normalize_str(custom.get("origem", "")),
                    unidade=_normalize_str(custom.get("nome_unidade", ""))
                    or _normalize_str(custom.get("id_unidade", "")),
                    contrato_id=_normalize_str(custom.get("contrato_id", "")),
                    link_contrato=_normalize_str(custom.get("link_contrato", "")),
                    curso_inscricao=_normalize_str(custom.get("curso_inscricao", ""))
                    or _normalize_str(custom.get("insc_curso", "")),
                    modalidade=_normalize_str(custom.get("modalidade", ""))
                    or _normalize_str(custom.get("modalidade_comercial", "")),
                    tipo_curso=_normalize_str(custom.get("tipo_curso", "")),
                    escolaridade=_normalize_str(custom.get("escolaridade", "")),
                    id_origem=_normalize_str(custom.get("id_origem", ""))
                    or _normalize_str(custom.get("origem", "")),
                    custom_json=json.dumps(custom, ensure_ascii=True, sort_keys=True),
                )

                rows.append(PersonEventRow(person=person, event=event))

        return rows
