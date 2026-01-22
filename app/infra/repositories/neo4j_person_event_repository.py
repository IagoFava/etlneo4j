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
ON CREATE SET
  p.created_at = datetime()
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
  p.numero_end     = CASE WHEN row.pessoa.numero_end IS NULL OR row.pessoa.numero_end = "" THEN NULL ELSE row.pessoa.numero_end END,

  p.updated_at = datetime()

// ----------------------------
// INSCRICAO (entidade)
// ----------------------------
MERGE (i:Inscricao {bk: row.inscricao.bk})
ON CREATE SET
  i.created_at = datetime()
SET
  i.pessoa_cogna_id = row.inscricao.pessoa_cogna_id,
  i.sistema         = CASE WHEN row.inscricao.sistema IS NULL OR row.inscricao.sistema = "" THEN NULL ELSE row.inscricao.sistema END,
  i.id_oferta       = CASE WHEN row.inscricao.id_oferta IS NULL OR row.inscricao.id_oferta = "" THEN NULL ELSE row.inscricao.id_oferta END,
  i.tipo_ingresso   = CASE WHEN row.inscricao.tipo_ingresso IS NULL OR row.inscricao.tipo_ingresso = "" THEN NULL ELSE row.inscricao.tipo_ingresso END,
  i.insc_ciclo      = CASE WHEN row.inscricao.insc_ciclo IS NULL OR row.inscricao.insc_ciclo = "" THEN NULL ELSE row.inscricao.insc_ciclo END,
  i.periodo_captacao= CASE WHEN row.inscricao.periodo_captacao IS NULL OR row.inscricao.periodo_captacao = "" THEN NULL ELSE row.inscricao.periodo_captacao END,

  i.dt_inscrito = CASE
                    WHEN row.inscricao.dt_inscrito IS NULL OR row.inscricao.dt_inscrito = "" THEN NULL
                    ELSE datetime(row.inscricao.dt_inscrito)
                  END,
  i.dt_aprovado = CASE
                    WHEN row.inscricao.dt_aprovado IS NULL OR row.inscricao.dt_aprovado = "" THEN NULL
                    ELSE datetime(row.inscricao.dt_aprovado)
                  END,
  i.dt_matricula = CASE
                    WHEN row.inscricao.dt_matricula IS NULL OR row.inscricao.dt_matricula = "" THEN NULL
                    ELSE datetime(row.inscricao.dt_matricula)
                  END,
  i.dt_aceite_contrato = CASE
                    WHEN row.inscricao.dt_aceite_contrato IS NULL OR row.inscricao.dt_aceite_contrato = "" THEN NULL
                    ELSE datetime(row.inscricao.dt_aceite_contrato)
                  END,

  i.fl_inscrito    = row.inscricao.fl_inscrito,
  i.fl_aprovado    = row.inscricao.fl_aprovado,
  i.fl_matriculado = row.inscricao.fl_matriculado,

  i.status_ciclo_de_vida   = CASE WHEN row.inscricao.status_ciclo_de_vida IS NULL OR row.inscricao.status_ciclo_de_vida = "" THEN NULL ELSE row.inscricao.status_ciclo_de_vida END,
  i.status_step_do_funil   = CASE WHEN row.inscricao.status_step_do_funil IS NULL OR row.inscricao.status_step_do_funil = "" THEN NULL ELSE row.inscricao.status_step_do_funil END,
  i.top_match_percentage   = CASE WHEN row.inscricao.top_match_percentage IS NULL OR row.inscricao.top_match_percentage = "" THEN NULL ELSE row.inscricao.top_match_percentage END,

  i.latest_event_name = CASE WHEN row.inscricao.latest_event_name IS NULL OR row.inscricao.latest_event_name = "" THEN NULL ELSE row.inscricao.latest_event_name END,
  i.latest_event_timestamp = CASE
                               WHEN row.inscricao.latest_event_timestamp IS NULL OR row.inscricao.latest_event_timestamp = "" THEN NULL
                               ELSE datetime(row.inscricao.latest_event_timestamp)
                             END,

  i.updated_at = datetime()

// ----------------------------
// RELACIONAMENTO BASE (Pessoa -> Inscricao)
// ----------------------------
MERGE (p)-[ti:TEM_INSCRICAO {bk: row.inscricao.bk}]->(i)
ON CREATE SET
  ti.created_at = datetime()
SET
  ti.updated_at = datetime()

// ----------------------------
// STATUS (associa Pessoa por INSCRITO/APROVADO/MATRICULADO/ACEITE_CONTRATO)
// ----------------------------
FOREACH (_ IN CASE WHEN row.inscricao.dt_inscrito IS NULL OR row.inscricao.dt_inscrito = "" THEN [] ELSE [1] END |
  MERGE (p)-[r:INSCRITO {bk: row.inscricao.bk}]->(i)
  ON CREATE SET r.created_at = datetime()
  SET r.timestamp = datetime(row.inscricao.dt_inscrito),
      r.updated_at = datetime()
)

FOREACH (_ IN CASE WHEN row.inscricao.dt_aprovado IS NULL OR row.inscricao.dt_aprovado = "" THEN [] ELSE [1] END |
  MERGE (p)-[r:APROVADO {bk: row.inscricao.bk}]->(i)
  ON CREATE SET r.created_at = datetime()
  SET r.timestamp = datetime(row.inscricao.dt_aprovado),
      r.updated_at = datetime()
)

FOREACH (_ IN CASE WHEN row.inscricao.dt_matricula IS NULL OR row.inscricao.dt_matricula = "" THEN [] ELSE [1] END |
  MERGE (p)-[r:MATRICULADO {bk: row.inscricao.bk}]->(i)
  ON CREATE SET r.created_at = datetime()
  SET r.timestamp = datetime(row.inscricao.dt_matricula),
      r.updated_at = datetime()
)

FOREACH (_ IN CASE WHEN row.inscricao.dt_aceite_contrato IS NULL OR row.inscricao.dt_aceite_contrato = "" THEN [] ELSE [1] END |
  MERGE (p)-[r:ACEITE_CONTRATO {bk: row.inscricao.bk}]->(i)
  ON CREATE SET r.created_at = datetime()
  SET r.timestamp = datetime(row.inscricao.dt_aceite_contrato),
      r.updated_at = datetime()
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
  ON CREATE SET u.created_at = datetime()
  SET
    u.nome_unidade = CASE WHEN row.unidade.nome_unidade IS NULL OR row.unidade.nome_unidade = "" THEN NULL ELSE row.unidade.nome_unidade END,
    u.cep_unidade  = CASE WHEN row.unidade.cep_unidade  IS NULL OR row.unidade.cep_unidade  = "" THEN NULL ELSE row.unidade.cep_unidade  END,
    u.updated_at   = datetime()
  MERGE (i)-[ru:NA_UNIDADE]->(u)
  ON CREATE SET ru.created_at = datetime()
  SET ru.updated_at = datetime()
)

// ----------------------------
// MARCA (associa a Inscricao)
// ----------------------------
FOREACH (_ IN CASE WHEN row.marca IS NULL OR row.marca.nome IS NULL OR row.marca.nome = "" THEN [] ELSE [1] END |
  MERGE (m:Marca {nome: row.marca.nome})
  ON CREATE SET m.created_at = datetime()
  SET m.updated_at = datetime()
  MERGE (i)-[rm:DA_MARCA]->(m)
  ON CREATE SET rm.created_at = datetime()
  SET rm.updated_at = datetime()
)

// ----------------------------
// CURSO (associa a Inscricao)
// + ESCOLARIDADE + MODALIDADE (associam a Curso)
// ----------------------------
FOREACH (_ IN CASE WHEN curso_key IS NULL OR curso_key = "" THEN [] ELSE [1] END |
  MERGE (c:Curso {curso_key: curso_key})
  ON CREATE SET c.created_at = datetime()
  SET
    c.nome             = row.curso.nome,
    c.area_conhecimento= CASE WHEN row.curso.area_conhecimento IS NULL OR row.curso.area_conhecimento = "" THEN NULL ELSE row.curso.area_conhecimento END,
    c.tipo_curso       = CASE WHEN row.curso.tipo_curso IS NULL OR row.curso.tipo_curso = "" THEN NULL ELSE row.curso.tipo_curso END,
    c.id_produto       = CASE WHEN row.curso.id_produto IS NULL OR row.curso.id_produto = "" THEN NULL ELSE row.curso.id_produto END,
    c.name_produto     = CASE WHEN row.curso.name_produto IS NULL OR row.curso.name_produto = "" THEN NULL ELSE row.curso.name_produto END,
    c.top_course       = CASE WHEN row.curso.top_course IS NULL OR row.curso.top_course = "" THEN NULL ELSE row.curso.top_course END,
    c.all_courses      = CASE WHEN row.curso.all_courses IS NULL OR row.curso.all_courses = "" THEN NULL ELSE row.curso.all_courses END,
    c.curso_interesse  = CASE WHEN row.curso.curso_interesse IS NULL OR row.curso.curso_interesse = "" THEN NULL ELSE row.curso.curso_interesse END,
    c.curso_matricula  = CASE WHEN row.curso.curso_matricula IS NULL OR row.curso.curso_matricula = "" THEN NULL ELSE row.curso.curso_matricula END,
    c.updated_at       = datetime()
  MERGE (i)-[rc:DO_CURSO]->(c)
  ON CREATE SET rc.created_at = datetime()
  SET rc.updated_at = datetime()

  // ESCOLARIDADE
  FOREACH (__ IN CASE WHEN row.escolaridade IS NULL THEN [] ELSE [1] END |
    MERGE (es:Escolaridade {curso_key: curso_key})
    ON CREATE SET es.created_at = datetime()
    SET
      es.curso_nome      = row.escolaridade.curso_nome,
      es.nivel_academico = CASE WHEN row.escolaridade.nivel_academico IS NULL OR row.escolaridade.nivel_academico = "" THEN NULL ELSE row.escolaridade.nivel_academico END,
      es.escolaridade    = CASE WHEN row.escolaridade.escolaridade IS NULL OR row.escolaridade.escolaridade = "" THEN NULL ELSE row.escolaridade.escolaridade END,
      es.ano_ensino_medio= CASE WHEN row.escolaridade.ano_ensino_medio IS NULL THEN NULL ELSE toInteger(row.escolaridade.ano_ensino_medio) END,
      es.nota_enem       = row.escolaridade.nota_enem,
      es.updated_at      = datetime()
    MERGE (c)-[res:TEM_ESCOLARIDADE]->(es)
    ON CREATE SET res.created_at = datetime()
    SET res.updated_at = datetime()
  )

  // MODALIDADE
  FOREACH (__ IN CASE WHEN row.modalidade IS NULL THEN [] ELSE [1] END |
    MERGE (mo:Modalidade {curso_key: curso_key})
    ON CREATE SET mo.created_at = datetime()
    SET
      mo.curso_nome            = row.modalidade.curso_nome,
      mo.modalidade            = CASE WHEN row.modalidade.modalidade IS NULL OR row.modalidade.modalidade = "" THEN NULL ELSE row.modalidade.modalidade END,
      mo.sub_modalidade        = CASE WHEN row.modalidade.sub_modalidade IS NULL OR row.modalidade.sub_modalidade = "" THEN NULL ELSE row.modalidade.sub_modalidade END,
      mo.modalidade_comercial  = CASE WHEN row.modalidade.modalidade_comercial IS NULL OR row.modalidade.modalidade_comercial = "" THEN NULL ELSE row.modalidade.modalidade_comercial END,
      mo.interesse_modalidade  = CASE WHEN row.modalidade.interesse_modalidade IS NULL OR row.modalidade.interesse_modalidade = "" THEN NULL ELSE row.modalidade.interesse_modalidade END,
      mo.updated_at            = datetime()
    MERGE (c)-[rmo:TEM_MODALIDADE]->(mo)
    ON CREATE SET rmo.created_at = datetime()
    SET rmo.updated_at = datetime()
  )
)

// ----------------------------
// CONTRATO (associa a Inscricao)
// ----------------------------
FOREACH (_ IN CASE WHEN row.contrato IS NULL THEN [] ELSE [1] END |
  MERGE (ct:Contrato {inscricao_bk: row.inscricao.bk})
  ON CREATE SET ct.created_at = datetime()
  SET
    ct.link_contrato   = CASE WHEN row.contrato.link_contrato IS NULL OR row.contrato.link_contrato = "" THEN NULL ELSE row.contrato.link_contrato END,
    ct.status_contrato = CASE WHEN row.contrato.status_contrato IS NULL OR row.contrato.status_contrato = "" THEN NULL ELSE row.contrato.status_contrato END,
    ct.link_checkout   = CASE WHEN row.contrato.link_checkout IS NULL OR row.contrato.link_checkout = "" THEN NULL ELSE row.contrato.link_checkout END,
    ct.metodo_pagamento= CASE WHEN row.contrato.metodo_pagamento IS NULL OR row.contrato.metodo_pagamento = "" THEN NULL ELSE row.contrato.metodo_pagamento END,
    ct.amount          = CASE WHEN row.contrato.amount IS NULL OR row.contrato.amount = "" THEN NULL ELSE row.contrato.amount END,
    ct.valor_matricula = CASE WHEN row.contrato.valor_matricula IS NULL THEN NULL ELSE toInteger(row.contrato.valor_matricula) END,
    ct.valor_mensalidade = CASE WHEN row.contrato.valor_mensalidade IS NULL THEN NULL ELSE toInteger(row.contrato.valor_mensalidade) END,
    ct.status_pagamento= CASE WHEN row.contrato.status_pagamento IS NULL OR row.contrato.status_pagamento = "" THEN NULL ELSE row.contrato.status_pagamento END,
    ct.customer_id     = CASE WHEN row.contrato.customer_id IS NULL OR row.contrato.customer_id = "" THEN NULL ELSE row.contrato.customer_id END,
    ct.customer_from   = CASE WHEN row.contrato.customer_from IS NULL OR row.contrato.customer_from = "" THEN NULL ELSE row.contrato.customer_from END,
    ct.link_area_do_candidato = CASE WHEN row.contrato.link_area_do_candidato IS NULL OR row.contrato.link_area_do_candidato = "" THEN NULL ELSE row.contrato.link_area_do_candidato END,
    ct.updated_at      = datetime()
  MERGE (i)-[rct:TEM_CONTRATO]->(ct)
  ON CREATE SET rct.created_at = datetime()
  SET rct.updated_at = datetime()
)

// ----------------------------
// CANAL (associa a Inscricao)
// ----------------------------
FOREACH (_ IN CASE WHEN canal_key IS NULL OR canal_key = "" THEN [] ELSE [1] END |
  MERGE (ch:Canal {canal_key: canal_key})
  ON CREATE SET ch.created_at = datetime()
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
    ch.customer_phone   = CASE WHEN row.canal.customer_phone IS NULL OR row.canal.customer_phone = "" THEN NULL ELSE row.canal.customer_phone END,

    ch.updated_at       = datetime()
  MERGE (i)-[rch:VIA_CANAL]->(ch)
  ON CREATE SET rch.created_at = datetime()
  SET rch.updated_at = datetime()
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
            {"person": asdict(row.person), "event": asdict(row.event)} for row in rows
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
