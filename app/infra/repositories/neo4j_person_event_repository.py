import logging
from dataclasses import asdict
from typing import List

from app.application.dtos.person_event_dto import PersonEventRow
from app.application.ports.person_event_repository import PersonEventRepository


CYPHER_UPSERT = """
UNWIND $rows AS row

// ----------------------------
// PESSOA (entidade)
// ----------------------------
MERGE (p:Pessoa {cogna_id: row.pessoa.cogna_id})
SET
  p.name     = row.pessoa.name,
  p.surname  = row.pessoa.surname,
  p.birthday = CASE
                 WHEN row.pessoa.birthday IS NULL OR row.pessoa.birthday = "" THEN NULL
                 ELSE datetime(row.pessoa.birthday)
               END,
  p.email    = row.pessoa.email,
  p.cpf      = row.pessoa.cpf,
  p.phone    = row.pessoa.phone,

  // extras (se existirem no seu schema)
  p.language       = CASE WHEN row.pessoa.language IS NULL OR row.pessoa.language = "" THEN NULL ELSE row.pessoa.language END,
  p.sms_optin      = row.pessoa.sms_optin,
  p.gdpr_optin     = row.pessoa.gdpr_optin,
  p.email_optin    = row.pessoa.email_optin,
  p.whatsapp_optin = row.pessoa.whatsapp_optin,
  p.cep            = CASE WHEN row.pessoa.cep IS NULL OR row.pessoa.cep = "" THEN NULL ELSE row.pessoa.cep END,
  p.bairro         = CASE WHEN row.pessoa.bairro IS NULL OR row.pessoa.bairro = "" THEN NULL ELSE row.pessoa.bairro END,
  p.cidade         = CASE WHEN row.pessoa.cidade IS NULL OR row.pessoa.cidade = "" THEN NULL ELSE row.pessoa.cidade END,
  p.estado         = CASE WHEN row.pessoa.estado IS NULL OR row.pessoa.estado = "" THEN NULL ELSE row.pessoa.estado END,
  p.numero_end     = CASE WHEN row.pessoa.numero_end IS NULL OR row.pessoa.numero_end = "" THEN NULL ELSE row.pessoa.numero_end END

// ----------------------------
// INSCRICAO (entidade)
// ----------------------------
MERGE (i:Inscricao {bk: row.inscricao.bk})
SET
  i.sistema         = CASE WHEN row.inscricao.sistema IS NULL OR row.inscricao.sistema = "" THEN NULL ELSE row.inscricao.sistema END,
  i.id_oferta       = CASE WHEN row.inscricao.id_oferta IS NULL OR row.inscricao.id_oferta = "" THEN NULL ELSE row.inscricao.id_oferta END,
  i.tipo_ingresso   = CASE WHEN row.inscricao.tipo_ingresso IS NULL OR row.inscricao.tipo_ingresso = "" THEN NULL ELSE row.inscricao.tipo_ingresso END,
  i.insc_ciclo      = CASE WHEN row.inscricao.insc_ciclo IS NULL OR row.inscricao.insc_ciclo = "" THEN NULL ELSE row.inscricao.insc_ciclo END,
  i.periodo_captacao= CASE WHEN row.inscricao.periodo_captacao IS NULL OR row.inscricao.periodo_captacao = "" THEN NULL ELSE row.inscricao.periodo_captacao END,

  i.status_ciclo_de_vida   = CASE WHEN row.inscricao.status_ciclo_de_vida IS NULL OR row.inscricao.status_ciclo_de_vida = "" THEN NULL ELSE row.inscricao.status_ciclo_de_vida END,
  i.status_step_do_funil   = CASE WHEN row.inscricao.status_step_do_funil IS NULL OR row.inscricao.status_step_do_funil = "" THEN NULL ELSE row.inscricao.status_step_do_funil END,
  i.top_match_percentage   = CASE WHEN row.inscricao.top_match_percentage IS NULL OR row.inscricao.top_match_percentage = "" THEN NULL ELSE row.inscricao.top_match_percentage END,

  i.latest_event_name = CASE WHEN row.inscricao.latest_event_name IS NULL OR row.inscricao.latest_event_name = "" THEN NULL ELSE row.inscricao.latest_event_name END,
  i.latest_event_timestamp = CASE
                               WHEN row.inscricao.latest_event_timestamp IS NULL OR row.inscricao.latest_event_timestamp = "" THEN NULL
                               ELSE datetime(row.inscricao.latest_event_timestamp)
                             END

// ----------------------------
// STATUS (associa Pessoa por INSCRITO/APROVADO/MATRICULADO/ACEITE_CONTRATO)
// Baseado nos event_name dos eventos processados
// ----------------------------
WITH row, p, i
UNWIND CASE WHEN row.eventos_processados IS NULL THEN [] ELSE row.eventos_processados END AS evento
WITH row, p, i, evento
WHERE evento.event_name IN ["INSCRITO", "APROVADO", "MATRICULADO", "ACEITE_CONTRATO"]
WITH row, p, i, evento
FOREACH (_ IN CASE WHEN evento.event_name = "INSCRITO" THEN [1] ELSE [] END |
  MERGE (p)-[r:INSCRITO]->(i)
  SET r.dt_inscrito = CASE 
    WHEN evento.timestamp IS NULL OR evento.timestamp = "" THEN r.dt_inscrito
    ELSE datetime(evento.timestamp)
  END
)
FOREACH (_ IN CASE WHEN evento.event_name = "APROVADO" THEN [1] ELSE [] END |
  MERGE (p)-[r:APROVADO]->(i)
  SET r.dt_aprovado = CASE 
    WHEN evento.timestamp IS NULL OR evento.timestamp = "" THEN r.dt_aprovado
    ELSE datetime(evento.timestamp)
  END
)
FOREACH (_ IN CASE WHEN evento.event_name = "MATRICULADO" THEN [1] ELSE [] END |
  MERGE (p)-[r:MATRICULADO]->(i)
  SET r.dt_matriculado = CASE 
    WHEN evento.timestamp IS NULL OR evento.timestamp = "" THEN r.dt_matriculado
    ELSE datetime(evento.timestamp)
  END
)
FOREACH (_ IN CASE WHEN evento.event_name = "ACEITE_CONTRATO" THEN [1] ELSE [] END |
  MERGE (p)-[r:ACEITE_CONTRATO]->(i)
)
WITH row, p, i

// Fallback: Se não houver eventos_processados, usa os timestamps antigos (compatibilidade)
FOREACH (_ IN CASE 
  WHEN (row.eventos_processados IS NULL OR size(row.eventos_processados) = 0) 
       AND row.inscricao.dt_inscrito IS NOT NULL 
       AND row.inscricao.dt_inscrito <> "" 
  THEN [1] ELSE [] 
END |
  MERGE (p)-[r:INSCRITO]->(i)
  SET r.dt_inscrito = datetime(row.inscricao.dt_inscrito)
)

FOREACH (_ IN CASE 
  WHEN (row.eventos_processados IS NULL OR size(row.eventos_processados) = 0) 
       AND row.inscricao.dt_aprovado IS NOT NULL 
       AND row.inscricao.dt_aprovado <> "" 
  THEN [1] ELSE [] 
END |
  MERGE (p)-[r:APROVADO]->(i)
  SET r.dt_aprovado = datetime(row.inscricao.dt_aprovado)
)

FOREACH (_ IN CASE 
  WHEN (row.eventos_processados IS NULL OR size(row.eventos_processados) = 0) 
       AND row.inscricao.dt_matricula IS NOT NULL 
       AND row.inscricao.dt_matricula <> "" 
  THEN [1] ELSE [] 
END |
  MERGE (p)-[r:MATRICULADO]->(i)
  SET r.dt_matriculado = datetime(row.inscricao.dt_matricula)
)

FOREACH (_ IN CASE 
  WHEN (row.eventos_processados IS NULL OR size(row.eventos_processados) = 0) 
       AND row.inscricao.dt_aceite_contrato IS NOT NULL 
       AND row.inscricao.dt_aceite_contrato <> "" 
  THEN [1] ELSE [] 
END |
  MERGE (p)-[r:ACEITE_CONTRATO]->(i)
)

WITH row, p, i,
     CASE
       WHEN row.curso IS NULL THEN NULL
       ELSE coalesce(row.curso.id_produto, row.curso.nome)
     END AS curso_key,
     CASE
       WHEN row.canal IS NULL THEN NULL
       ELSE coalesce(row.canal.channel_id, toString(row.canal.chave_canal_vendas), toString(row.canal.origem), row.canal.channel_name)
     END AS canal_key

// ----------------------------
// UNIDADE (associa a Inscricao)
// ----------------------------
FOREACH (_ IN CASE WHEN row.unidade IS NULL OR row.unidade.id_unidade IS NULL OR row.unidade.id_unidade = "" THEN [] ELSE [1] END |
  MERGE (u:Unidade {id_unidade: row.unidade.id_unidade})
  SET
    u.nome_unidade = CASE WHEN row.unidade.nome_unidade IS NULL OR row.unidade.nome_unidade = "" THEN NULL ELSE row.unidade.nome_unidade END,
    u.cep_unidade  = CASE WHEN row.unidade.cep_unidade  IS NULL OR row.unidade.cep_unidade  = "" THEN NULL ELSE row.unidade.cep_unidade  END
  MERGE (i)-[ru:NA_UNIDADE]->(u)
)

// ----------------------------
// MARCA (associa a Inscricao)
// ----------------------------
FOREACH (_ IN CASE WHEN row.marca IS NULL OR row.marca.nome IS NULL OR row.marca.nome = "" THEN [] ELSE [1] END |
  MERGE (m:Marca {nome: row.marca.nome})
  MERGE (i)-[rm:DA_MARCA]->(m)
)

// ----------------------------
// CURSO (associa a Inscricao)
// + ESCOLARIDADE + MODALIDADE (associam a Curso)
// ----------------------------
FOREACH (_ IN CASE WHEN curso_key IS NULL OR curso_key = "" THEN [] ELSE [1] END |
  MERGE (c:Curso {curso_key: curso_key})
  SET
    c.nome             = row.curso.nome,
    c.area_conhecimento= CASE WHEN row.curso.area_conhecimento IS NULL OR row.curso.area_conhecimento = "" THEN NULL ELSE row.curso.area_conhecimento END,
    c.tipo_curso       = CASE WHEN row.curso.tipo_curso IS NULL OR row.curso.tipo_curso = "" THEN NULL ELSE row.curso.tipo_curso END,
    c.id_produto       = CASE WHEN row.curso.id_produto IS NULL OR row.curso.id_produto = "" THEN NULL ELSE row.curso.id_produto END,
    c.name_produto     = CASE WHEN row.curso.name_produto IS NULL OR row.curso.name_produto = "" THEN NULL ELSE row.curso.name_produto END,
    c.top_course       = CASE WHEN row.curso.top_course IS NULL OR row.curso.top_course = "" THEN NULL ELSE row.curso.top_course END,
    c.all_courses      = CASE WHEN row.curso.all_courses IS NULL OR row.curso.all_courses = "" THEN NULL ELSE row.curso.all_courses END,
    c.curso_interesse  = CASE WHEN row.curso.curso_interesse IS NULL OR row.curso.curso_interesse = "" THEN NULL ELSE row.curso.curso_interesse END,
    c.curso_matricula  = CASE WHEN row.curso.curso_matricula IS NULL OR row.curso.curso_matricula = "" THEN NULL ELSE row.curso.curso_matricula END
  MERGE (i)-[rc:DO_CURSO]->(c)

  // ESCOLARIDADE
  FOREACH (__ IN CASE WHEN row.escolaridade IS NULL OR row.escolaridade.nivel_academico IS NULL OR row.escolaridade.nivel_academico = "" THEN [] ELSE [1] END |
    MERGE (es:Escolaridade {nivel_academico: row.escolaridade.nivel_academico})
    MERGE (c)-[res:TEM_ESCOLARIDADE]->(es)
  )

  // MODALIDADE
  FOREACH (__ IN CASE WHEN row.modalidade IS NULL OR row.modalidade.modalidade IS NULL OR row.modalidade.modalidade = "" THEN [] ELSE [1] END |
    MERGE (mo:Modalidade {modalidade: row.modalidade.modalidade})
    MERGE (c)-[rmo:TEM_MODALIDADE]->(mo)
  )
)

// ----------------------------
// CONTRATO (associa a Inscricao)
// ----------------------------
FOREACH (_ IN CASE WHEN row.contrato IS NULL OR row.contrato.link_area_do_candidato IS NULL OR row.contrato.link_area_do_candidato = "" THEN [] ELSE [1] END |
  MERGE (ct:Contrato {link_area_do_candidato: row.contrato.link_area_do_candidato})
  SET
    ct.status_contrato = CASE WHEN row.contrato.status_contrato IS NULL OR row.contrato.status_contrato = "" THEN NULL ELSE row.contrato.status_contrato END,
    ct.status_pagamento = CASE WHEN row.contrato.status_pagamento IS NULL OR row.contrato.status_pagamento = "" THEN NULL ELSE row.contrato.status_pagamento END,
    ct.valor_mensalidade = CASE WHEN row.contrato.valor_mensalidade IS NULL THEN NULL ELSE toInteger(row.contrato.valor_mensalidade) END
  MERGE (i)-[rct:TEM_CONTRATO]->(ct)
)

// ----------------------------
// CANAL (associa a Inscricao)
// ----------------------------
FOREACH (_ IN CASE WHEN canal_key IS NULL OR canal_key = "" THEN [] ELSE [1] END |
  MERGE (ch:Canal {canal_key: canal_key})
  SET
    ch.origem           = row.canal.origem,
    ch.chave_canal_vendas = row.canal.chave_canal_vendas,
    ch.channel_id       = CASE WHEN row.canal.channel_id IS NULL OR row.canal.channel_id = "" THEN NULL ELSE row.canal.channel_id END,
    ch.channel_name     = CASE WHEN row.canal.channel_name IS NULL OR row.canal.channel_name = "" THEN NULL ELSE row.canal.channel_name END,

    ch.group_campaignid = CASE WHEN row.canal.group_campaignid IS NULL OR row.canal.group_campaignid = "" THEN NULL ELSE row.canal.group_campaignid END,
    ch.client_id        = CASE WHEN row.canal.client_id IS NULL OR row.canal.client_id = "" THEN NULL ELSE row.canal.client_id END,
    ch.group_id         = CASE WHEN row.canal.group_id IS NULL OR row.canal.group_id = "" THEN NULL ELSE row.canal.group_id END,
    ch.group_name       = CASE WHEN row.canal.group_name IS NULL OR row.canal.group_name = "" THEN NULL ELSE row.canal.group_name END,
    ch.group_type       = CASE WHEN row.canal.group_type IS NULL OR row.canal.group_type = "" THEN NULL ELSE row.canal.group_type END,
    ch.grupo_nome       = CASE WHEN row.canal.grupo_nome IS NULL OR row.canal.grupo_nome = "" THEN NULL ELSE row.canal.grupo_nome END,
    ch.grupo_whatsapp   = CASE WHEN row.canal.grupo_whatsapp IS NULL OR row.canal.grupo_whatsapp = "" THEN NULL ELSE row.canal.grupo_whatsapp END,

    ch.seller_id        = CASE WHEN row.canal.seller_id IS NULL OR row.canal.seller_id = "" THEN NULL ELSE row.canal.seller_id END,
    ch.seller_name      = CASE WHEN row.canal.seller_name IS NULL OR row.canal.seller_name = "" THEN NULL ELSE row.canal.seller_name END,
    ch.seller_email     = CASE WHEN row.canal.seller_email IS NULL OR row.canal.seller_email = "" THEN NULL ELSE row.canal.seller_email END,
    ch.seller_cellphone = CASE WHEN row.canal.seller_cellphone IS NULL OR row.canal.seller_cellphone = "" THEN NULL ELSE row.canal.seller_cellphone END,
    ch.customer_phone   = CASE WHEN row.canal.customer_phone IS NULL OR row.canal.customer_phone = "" THEN NULL ELSE row.canal.customer_phone END
  MERGE (i)-[rch:VIA_CANAL]->(ch)
)

RETURN count(*) AS total
"""


class Neo4jPersonEventRepository(PersonEventRepository):
    def __init__(self, driver: object, database: str) -> None:
        self._driver = driver
        self._database = database
        self._logger = logging.getLogger(__name__)

    def upsert_rows(self, rows: List[PersonEventRow]) -> int:
        if not rows:
            return 0

        cypher_rows = [
            {
                "pessoa": asdict(row.pessoa),
                "inscricao": asdict(row.inscricao),
                "unidade": asdict(row.unidade) if row.unidade else None,
                "marca": asdict(row.marca) if row.marca else None,
                "curso": asdict(row.curso) if row.curso else None,
                "contrato": asdict(row.contrato) if row.contrato else None,
                "canal": asdict(row.canal) if row.canal else None,
                "escolaridade": asdict(row.escolaridade) if row.escolaridade else None,
                "modalidade": asdict(row.modalidade) if row.modalidade else None,
                "eventos_processados": row.eventos_processados if row.eventos_processados else None,
            }
            for row in rows
        ]

        with self._driver.session(database=self._database) as session:
            result = session.run(CYPHER_UPSERT, rows=cypher_rows)
            rec = result.single()
            summary = result.consume()
            counters = summary.counters

            self._logger.info(
                "Neo4j counters nodes_created=%s relationships_created=%s properties_set=%s",
                counters.nodes_created,
                counters.relationships_created,
                counters.properties_set,
            )
            self._logger.info("Neo4j total retornado: %s", rec["total"] if rec else None)

        return len(rows)

    def close(self) -> None:
        self._driver.close()
