import logging
from typing import Any, Dict

from app.application.ports.person_event_repository import PersonEventRepository
from app.application.services.payload_transformer import PayloadTransformer
from app.application.services.pubsub_decoder import PubSubDecoder


class ProcessPubSubMessage:
    def __init__(
        self,
        repository: PersonEventRepository,
        transformer: PayloadTransformer,
    ) -> None:
        self._repository = repository
        self._transformer = transformer
        self._decoder = PubSubDecoder()
        self._logger = logging.getLogger(__name__)

    def exec(self, message: Dict[str, Any]) -> int:
        data = message.get("data", "")
        payload = self._decoder.decode_to_payload(data)
        rows = self._transformer.transform(payload)

        if not rows:
            self._logger.info("Payload sem rows geradas")
            return 0

        total = self._repository.upsert_rows(rows)
        self._logger.info("Rows persistidas: %s", total)
        return total
