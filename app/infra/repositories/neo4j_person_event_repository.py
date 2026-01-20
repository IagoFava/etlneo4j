import logging
from dataclasses import asdict
from typing import List

from app.application.dtos.person_event_dto import PersonEventRow
from app.application.ports.person_event_repository import PersonEventRepository


CYPHER_UPSERT = """
UNWIND $rows AS row

// ----------------------------
// PERSON (entidade)
// ----------------------------
MERGE (p:Person {cogna_id: row.person.cogna_id})
ON CREATE SET
  p.created_at = datetime(),
  p.name       = row.person.name,
  p.surname    = row.person.surname,
  p.birthday   = CASE WHEN row.person.birthday = "" THEN NULL ELSE datetime(row.person.birthday) END,
  p.email      = row.person.email,
  p.cpf        = row.person.cpf,
  p.phone      = row.person.phone
SET
  p.updated_at = datetime()

// ----------------------------
// EVENT (entidade)
// ----------------------------
MERGE (e:Event {event_id: row.event.event_id})
ON CREATE SET e.created_at = datetime()
SET
  e.event_name      = row.event.event_name,
  e.timestamp       = CASE WHEN row.event.timestamp = "" THEN NULL ELSE datetime(row.event.timestamp) END,
  e.bk              = row.event.bk,

  // tudo do evento como propriedade (sem dimensoes)
  e.marca           = row.event.marca,
  e.canal           = row.event.canal,
  e.unidade         = row.event.unidade,
  e.contrato_id     = row.event.contrato_id,
  e.link_contrato   = row.event.link_contrato,
  e.curso_inscricao = row.event.curso_inscricao,
  e.modalidade      = row.event.modalidade,
  e.tipo_curso      = row.event.tipo_curso,
  e.escolaridade    = row.event.escolaridade,
  e.id_origem       = row.event.id_origem,

  // opcional: auditoria/debug
  e.custom_json     = row.event.custom_json,

  e.updated_at      = datetime()

// ----------------------------
// RELACIONAMENTO (liga Person <-> Event)
// ----------------------------
MERGE (p)-[r:FEZ {event_id: row.event.event_id}]->(e)
ON CREATE SET
  r.created_at = datetime()
SET
  r.bk         = row.event.bk,
  r.event_name = row.event.event_name,
  r.timestamp  = CASE WHEN row.event.timestamp = "" THEN NULL ELSE datetime(row.event.timestamp) END,
  r.updated_at = datetime()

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
