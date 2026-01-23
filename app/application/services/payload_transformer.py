import json
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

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


# Substitui o antigo PersonEventRow (que dependia de Event)
@dataclass(frozen=True)
class PessoaInscricaoRow:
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


def _is_missing(value: Any) -> bool:
    return value is None or (isinstance(value, str) and value.strip() == "")


def _normalize_event_name(value: Any) -> str:
    # agora padroniza como STATUS, em caixa alta
    return _normalize_str(value).upper()


def _parse_bool_01(value: Any) -> Optional[bool]:
    if _is_missing(value):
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


def _parse_int(value: Any) -> Optional[int]:
    if _is_missing(value):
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


def _merge_prefer_non_missing(primary: Dict[str, Any], fallback: Dict[str, Any]) -> Dict[str, Any]:
    """
    primary ganha quando NÃO está vazio (None / "" são considerados vazios).
    fallback entra para completar.
    """
    out: Dict[str, Any] = dict(fallback or {})
    for k, v in (primary or {}).items():
        if not _is_missing(v):
            out[k] = v
        elif k not in out:
            out[k] = v
    return out


def _iso_ts(ev: Dict[str, Any]) -> str:
    # timestamps ISO ordenam bem como string
    return _normalize_str(ev.get("timestamp", ""))


class PayloadTransformer:
    """
    Remove Event (entidade antiga) e passa a gerar:
    Pessoa + Inscricao (+ Unidade/Marca/Curso/Contrato/Canal + Escolaridade/Modalidade).
    """

    def transform(self, payload: Dict[str, Any]) -> List[PessoaInscricaoRow]:
        users = _get(payload, "data.messageData.users", default=[]) or []
        rows: List[PessoaInscricaoRow] = []

        for user in users:
            cogna_id = _normalize_str(_get(user, "identifiers.custom.cogna_id", ""))
            if not cogna_id:
                continue

            # -------- Pessoa --------
            attr_custom = _get(user, "attributes.custom", default={}) or {}
            identifiers_custom = _get(user, "identifiers.custom", default={}) or {}

            pessoa = Pessoa(
                cogna_id=cogna_id,
                name=_normalize_str(_get(user, "attributes.name", "")),
                surname=_normalize_str(_get(user, "attributes.surname", "")),
                birthday=_normalize_str(_get(user, "attributes.birthday", "")),
                email=_normalize_str(_get(user, "identifiers.email", "")),
                cpf=_normalize_str(_get(user, "identifiers.custom.cpf", "")),
                phone=_normalize_str(_get(user, "identifiers.phone_number", ""))
                or _normalize_str(_get(user, "attributes.phone_number", "")),
                # extras (se sua Pessoa tiver esses campos; se não tiver, remova)
                language=_get(user, "attributes.language", None),
                sms_optin=_parse_bool_01(_get(user, "attributes.sms_optin", None)),
                gdpr_optin=_parse_bool_01(_get(user, "attributes.gdpr_optin", None)),
                email_optin=_parse_bool_01(_get(user, "attributes.email_optin", None)),
                whatsapp_optin=_parse_bool_01(_get(user, "attributes.whatsapp_optin", None)),
                cep=_normalize_str(attr_custom.get("cep", "")) or None,
                bairro=_normalize_str(attr_custom.get("bairro", "")) or None,
                cidade=_normalize_str(attr_custom.get("cidade", "")) or None,
                estado=_normalize_str(attr_custom.get("estado", "")) or None,
                numero_end=_normalize_str(attr_custom.get("numero_end", "")) or None,
            )

            # -------- Agrupa eventos por BK (1 inscrição por BK) --------
            events = user.get("events", []) or []
            events_by_bk: Dict[str, List[Dict[str, Any]]] = {}

            default_bk = _normalize_str(attr_custom.get("bk", ""))
            for ev in events:
                custom = _get(ev, "event_params.custom", default={}) or {}
                bk = _normalize_str(custom.get("bk", "")) or default_bk
                if not bk:
                    continue
                events_by_bk.setdefault(bk, []).append(ev)

            # Se não vier evento, mas vier BK no attributes.custom, cria uma “inscrição” mesmo assim
            if not events_by_bk and default_bk:
                events_by_bk[default_bk] = []

            # -------- Monta entidades por BK --------
            for bk, bk_events in events_by_bk.items():
                last_ev = max(bk_events, key=_iso_ts) if bk_events else {}
                last_custom = _get(last_ev, "event_params.custom", default={}) or {}

                # custom final: evento (last_custom) sobrepõe attributes.custom
                merged_custom = _merge_prefer_non_missing(last_custom, attr_custom)
                merged_custom["bk"] = bk  # garante bk do grupo

                # status -> timestamp (para INSCRITO/APROVADO/MATRICULADO/ACEITE_CONTRATO)
                status_events: Dict[str, str] = {}
                # Lista de eventos processados para criar relacionamentos baseados em event_name
                eventos_processados: List[Dict[str, str]] = []
                eventos_validos = {"INSCRITO", "APROVADO", "MATRICULADO", "ACEITE_CONTRATO"}
                
                for ev in bk_events:
                    en = _normalize_event_name(ev.get("event_name", ""))
                    ts = _normalize_str(ev.get("timestamp", ""))
                    if en and ts:
                        status_events[en] = ts
                        # Coleta eventos válidos para criar relacionamentos
                        # Aceita variações como "APROVADO_2", "APROVADO2", "aprovado_2", etc.
                        # Extrai o nome base do evento (remove sufixos numéricos e underscores)
                        event_base = en
                        # Remove sufixos como "_2", "2", "_3", etc.
                        for sufixo in ["_2", "_3", "_4", "_5", "2", "3", "4", "5"]:
                            if event_base.endswith(sufixo):
                                event_base = event_base[:-len(sufixo)]
                                break
                        # Verifica se o evento base está na lista de válidos
                        if event_base in eventos_validos:
                            eventos_processados.append({
                                "event_name": event_base,  # Usa a versão base (APROVADO, não APROVADO_2)
                                "timestamp": ts
                            })

                latest_event_name = _normalize_event_name(last_ev.get("event_name", "")) if last_ev else None
                latest_event_ts = _normalize_str(last_ev.get("timestamp", "")) if last_ev else None

                # -------- Inscricao --------
                inscricao = Inscricao(
                    bk=bk,
                    pessoa_cogna_id=pessoa.cogna_id,
                    sistema=_normalize_str(merged_custom.get("sistema", "")) or None,
                    id_oferta=_normalize_str(merged_custom.get("id_oferta", "")) or None,
                    tipo_ingresso=_normalize_str(merged_custom.get("tipo_ingresso", "")) or None,
                    insc_ciclo=_normalize_str(merged_custom.get("insc_ciclo", "")) or None,
                    periodo_captacao=_normalize_str(merged_custom.get("periodo_captacao", "")) or None,
                    dt_inscrito=_normalize_str(merged_custom.get("dt_inscrito", "")) or _normalize_str(merged_custom.get("insc_data", "")) or None,
                    dt_aprovado=_normalize_str(merged_custom.get("dt_aprovado", "")) or _normalize_str(merged_custom.get("dt_aprovado2", "")) or None,
                    dt_matricula=_normalize_str(merged_custom.get("dt_matricula", "")) or status_events.get("MATRICULADO"),
                    dt_aceite_contrato=status_events.get("ACEITE_CONTRATO"),
                    fl_inscrito=_parse_bool_01(merged_custom.get("fl_inscrito")),
                    fl_aprovado=_parse_bool_01(merged_custom.get("fl_aprovado")),
                    fl_matriculado=_parse_bool_01(merged_custom.get("fl_matriculado")),
                    status_ciclo_de_vida=_normalize_str(merged_custom.get("status_ciclo_de_vida", "")) or None,
                    status_step_do_funil=_normalize_str(merged_custom.get("status_step_do_funil", "")) or None,
                    top_match_percentage=_normalize_str(merged_custom.get("top_match_percentage", "")) or None,
                    latest_event_name=latest_event_name or None,
                    latest_event_timestamp=latest_event_ts or None,
                )

                # -------- Unidade --------
                unidade: Optional[Unidade] = None
                id_unidade = _normalize_str(merged_custom.get("id_unidade", ""))
                if id_unidade:
                    unidade = Unidade(
                        inscricao_bk=inscricao.bk,
                        id_unidade=id_unidade,
                        nome_unidade=_normalize_str(merged_custom.get("nome_unidade", "")) or None,
                        cep_unidade=_normalize_str(merged_custom.get("cep_unidade", "")) or None,
                    )

                # -------- Marca --------
                marca: Optional[Marca] = None
                nome_marca = _normalize_str(merged_custom.get("insc_marca", "")) or _normalize_str(merged_custom.get("marca", ""))
                if nome_marca:
                    marca = Marca(inscricao_bk=inscricao.bk, nome=nome_marca)

                # -------- Curso --------
                curso: Optional[Curso] = None
                nome_curso = (
                    _normalize_str(merged_custom.get("insc_curso", ""))
                    or _normalize_str(merged_custom.get("curso_inscricao", ""))
                    or _normalize_str(merged_custom.get("curso_matricula", ""))
                    or _normalize_str(merged_custom.get("curso_interesse", ""))
                )
                if nome_curso:
                    curso = Curso(
                        inscricao_bk=inscricao.bk,
                        nome=nome_curso,
                        area_conhecimento=_normalize_str(merged_custom.get("area_conhecimento", "")) or None,
                        tipo_curso=_normalize_str(merged_custom.get("tipo_curso", "")) or None,
                        id_produto=_normalize_str(merged_custom.get("id_produto", "")) or None,
                        name_produto=_normalize_str(merged_custom.get("name_produto", "")) or None,
                        top_course=_normalize_str(merged_custom.get("top_course", "")) or None,
                        all_courses=_normalize_str(merged_custom.get("all_courses", "")) or None,
                        curso_interesse=_normalize_str(merged_custom.get("curso_interesse", "")) or None,
                        curso_matricula=_normalize_str(merged_custom.get("curso_matricula", "")) or None,
                    )

                # -------- Contrato --------
                contrato: Optional[Contrato] = None
                has_contract_signal = any(
                    not _is_missing(merged_custom.get(k))
                    for k in (
                        "link_contrato",
                        "status_contrato",
                        "link_checkout",
                        "metodo_pagamento",
                        "valor_matricula",
                        "valor_mensalidade",
                        "status_pagamento",
                        "amount",
                    )
                )
                if has_contract_signal:
                    contrato = Contrato(
                        inscricao_bk=inscricao.bk,
                        link_contrato=_normalize_str(merged_custom.get("link_contrato", "")) or None,
                        status_contrato=_normalize_str(merged_custom.get("status_contrato", "")) or None,
                        link_checkout=_normalize_str(merged_custom.get("link_checkout", "")) or None,
                        metodo_pagamento=_normalize_str(merged_custom.get("metodo_pagamento", "")) or None,
                        amount=_normalize_str(merged_custom.get("amount", "")) or None,
                        valor_matricula=_parse_int(merged_custom.get("valor_matricula")),
                        valor_mensalidade=_parse_int(merged_custom.get("valor_mensalidade")),
                        status_pagamento=_normalize_str(merged_custom.get("status_pagamento", "")) or None,
                        customer_id=_normalize_str(merged_custom.get("customer_id", "")) or None,
                        customer_from=_normalize_str(merged_custom.get("customer_from", "")) or None,
                        link_area_do_candidato=_normalize_str(merged_custom.get("link_area_do_candidato", "")) or None,
                    )

                # -------- Canal --------
                canal: Optional[Canal] = None
                has_channel_signal = any(
                    not _is_missing(merged_custom.get(k))
                    for k in (
                        "origem",
                        "chave_canal_vendas",
                        "channel_id",
                        "channel_name",
                        "group_campaignid",
                        "client_id",
                        "group_id",
                        "seller_id",
                    )
                )
                if has_channel_signal:
                    canal = Canal(
                        inscricao_bk=inscricao.bk,
                        origem=merged_custom.get("origem"),
                        chave_canal_vendas=merged_custom.get("chave_canal_vendas"),
                        channel_id=_normalize_str(merged_custom.get("channel_id", "")) or None,
                        channel_name=_normalize_str(merged_custom.get("channel_name", "")) or None,
                        group_campaignid=_normalize_str(merged_custom.get("group_campaignid", "")) or None,
                        client_id=_normalize_str(merged_custom.get("client_id", "")) or None,
                        group_id=_normalize_str(merged_custom.get("group_id", "")) or None,
                        group_name=_normalize_str(merged_custom.get("group_name", "")) or None,
                        group_type=_normalize_str(merged_custom.get("group_type", "")) or None,
                        grupo_nome=_normalize_str(merged_custom.get("grupo_nome", "")) or None,
                        grupo_whatsapp=_normalize_str(merged_custom.get("grupo_whatsapp", "")) or None,
                        seller_id=_normalize_str(merged_custom.get("seller_id", "")) or None,
                        seller_name=_normalize_str(merged_custom.get("seller_name", "")) or None,
                        seller_email=_normalize_str(merged_custom.get("seller_email", "")) or None,
                        seller_cellphone=_normalize_str(merged_custom.get("seller_cellphone", "")) or None,
                        customer_phone=_normalize_str(merged_custom.get("customer_phone", "")) or None,
                    )

                # -------- Escolaridade / Modalidade (associadas ao Curso) --------
                escolaridade: Optional[Escolaridade] = None
                modalidade: Optional[Modalidade] = None

                if curso is not None:
                    escolaridade = Escolaridade(
                        curso_nome=curso.nome,
                        nivel_academico=_normalize_str(merged_custom.get("nivel_academico", "")) or None,
                        escolaridade=_normalize_str(merged_custom.get("escolaridade", "")) or None,
                        ano_ensino_medio=_parse_int(merged_custom.get("ano_ensino_medio")),
                        nota_enem=_parse_bool_01(merged_custom.get("nota_enem")),
                    )
                    modalidade = Modalidade(
                        curso_nome=curso.nome,
                        modalidade=_normalize_str(merged_custom.get("modalidade", "")) or None,
                        sub_modalidade=_normalize_str(merged_custom.get("sub_modalidade", "")) or None,
                        modalidade_comercial=_normalize_str(merged_custom.get("modalidade_comercial", "")) or None,
                        interesse_modalidade=_normalize_str(merged_custom.get("interesse_modalidade", "")) or None,
                    )

                rows.append(
                    PessoaInscricaoRow(
                        pessoa=pessoa,
                        inscricao=inscricao,
                        unidade=unidade,
                        marca=marca,
                        curso=curso,
                        contrato=contrato,
                        canal=canal,
                        escolaridade=escolaridade,
                        modalidade=modalidade,
                        eventos_processados=eventos_processados if eventos_processados else None,
                    )
                )

        return rows
