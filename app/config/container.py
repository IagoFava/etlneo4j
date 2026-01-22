from typing import List, Tuple
from neo4j import GraphDatabase

from app.application.services.payload_transformer import PayloadTransformer
from app.application.use_cases.process_pubsub_message import ProcessPubSubMessage
from app.config.env import settings
from app.infra.repositories.neo4j_person_event_repository import (
    Neo4jPersonEventRepository,
)


def _build_repository_and_transformer() -> Tuple[
    Neo4jPersonEventRepository, PayloadTransformer
]:
    driver = GraphDatabase.driver(
        settings.neo4j_uri, auth=(settings.neo4j_user, settings.neo4j_password)
    )
    repository = Neo4jPersonEventRepository(driver, settings.neo4j_database)

    transformer = PayloadTransformer()
    return repository, transformer


def build_process_pubsub_message() -> Tuple[ProcessPubSubMessage, List[object]]:
    repository, transformer = _build_repository_and_transformer()
    use_case = ProcessPubSubMessage(repository, transformer)

    closeables: List[object] = [repository]
    return use_case, closeables
