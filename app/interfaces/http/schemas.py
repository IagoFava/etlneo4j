from typing import Any, Dict, Optional

from pydantic import BaseModel, Field


class PubSubMessage(BaseModel):
    data: str = Field(default="")
    attributes: Optional[Dict[str, Any]] = None
    message_id: Optional[str] = Field(default=None, alias="messageId")
    publish_time: Optional[str] = Field(default=None, alias="publishTime")


class PubSubPushRequest(BaseModel):
    message: PubSubMessage
    subscription: Optional[str] = None
