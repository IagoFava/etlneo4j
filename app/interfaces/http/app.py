import logging

from fastapi import FastAPI

from app.config.container import build_process_pubsub_message
from app.config.logging import setup_logging
from app.interfaces.http.schemas import PubSubPushRequest


def create_app() -> FastAPI:
    setup_logging()
    app = FastAPI(title="PubSub Ingest", version="1.0.0")

    @app.post("/pubsub/push")
    def pubsub_push(body: PubSubPushRequest):
        logger = logging.getLogger(__name__)
        use_case, closeables = build_process_pubsub_message()
        try:
            use_case.exec(body.message.model_dump(by_alias=True))
        except Exception:
            logger.exception("Falha ao processar mensagem do Pub/Sub")
        finally:
            for closeable in closeables:
                try:
                    closeable.close()
                except Exception:
                    logger.exception("Falha ao fechar recurso")

        return {"status": "ok"}

    return app


app = create_app()
