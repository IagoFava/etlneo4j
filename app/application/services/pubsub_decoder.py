import base64
import json
from typing import Any, Dict


class PubSubDecoder:
    def decode_to_payload(self, base64_data: str) -> Dict[str, Any]:
        if not base64_data:
            raise ValueError("message.data is required")

        try:
            raw = base64.b64decode(base64_data).decode("utf-8")
        except Exception as exc:
            raise ValueError("Invalid base64 in message.data") from exc

        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError("Invalid JSON in message.data") from exc

        if not isinstance(payload, dict):
            raise ValueError("message.data must decode to a JSON object")

        return payload
