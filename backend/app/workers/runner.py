import signal
import sys
import threading
import time

from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.schemas.events import DomainEvent
from app.workers.ml_worker import dispatch_domain_event_to_jobs, process_job_message
from app.workers.redis_streams import redis_stream_queue
from app.events.kafka_bus import event_bus

logger = get_logger(__name__)
_shutdown = threading.Event()


def _kafka_dispatcher_loop() -> None:
    """Consume Kafka domain events and enqueue corresponding Redis Streams jobs."""
    settings = get_settings()
    if not settings.kafka_enabled:
        return
    topics = [
        f"{settings.kafka_topic_prefix}.audiouploaded",
        f"{settings.kafka_topic_prefix}.transcriptgenerated",
        f"{settings.kafka_topic_prefix}.interviewsubmitted",
    ]
    while not _shutdown.is_set():
        try:
            consumer = event_bus.create_consumer(topics)
            logger.info("Kafka dispatcher subscribed to topics: %s", topics)
            while not _shutdown.is_set():
                records = consumer.poll(timeout_ms=1000)
                for _tp, msgs in records.items():
                    for msg in msgs:
                        try:
                            event = DomainEvent.model_validate(msg.value)
                            dispatch_domain_event_to_jobs(event)
                        except Exception as exc:
                            logger.error("Failed dispatching Kafka message: %s", exc)
                if records:
                    consumer.commit()
        except Exception as exc:
            logger.warning("Kafka dispatcher loop error (%s); retrying in 5s.", exc)
            time.sleep(5)


def run_worker() -> None:
    settings = get_settings()
    configure_logging(settings.log_level)
    logger.info("Starting ML Processing Worker (redis_enabled=%s, kafka_enabled=%s)", settings.redis_enabled, settings.kafka_enabled)

    def _handle_sig(_signum, _frame):
        logger.info("Shutdown signal received for ML worker.")
        _shutdown.set()

    signal.signal(signal.SIGINT, _handle_sig)
    signal.signal(signal.SIGTERM, _handle_sig)

    if settings.kafka_enabled:
        t = threading.Thread(target=_kafka_dispatcher_loop, daemon=True)
        t.start()

    consumer_name = "ml-worker-1"
    while not _shutdown.is_set():
        try:
            messages = redis_stream_queue.consume_batch(consumer_name=consumer_name, count=5, block_ms=2000)
            for msg in messages:
                status = process_job_message(msg.payload)
                redis_stream_queue.ack_message(msg.message_id)
                logger.info(
                    "Processed stream message",
                    extra={"extra_data": {"message_id": msg.message_id, "status": status}},
                )
            if not settings.redis_enabled:
                time.sleep(0.5)
        except Exception as exc:
            logger.error("Worker loop error: %s", exc)
            time.sleep(2)


if __name__ == "__main__":
    run_worker()
    sys.exit(0)
