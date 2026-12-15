import json
from collections import deque
from threading import Lock
from typing import Callable, Optional

from kafka import KafkaConsumer, KafkaProducer
from kafka.errors import KafkaError

from app.core.config import get_settings
from app.core.logging import get_logger
from app.schemas.events import DomainEvent

logger = get_logger(__name__)


class EventBus:
    """
    Kafka-backed event publisher/consumer with a local in-process fallback
    when KAFKA_ENABLED=false (e.g., isolated unit tests).
    """

    def __init__(self) -> None:
        self._producer: Optional[KafkaProducer] = None
        self._local_events: deque[DomainEvent] = deque(maxlen=500)
        self._handlers: list[Callable[[DomainEvent], None]] = []
        self._lock = Lock()

    def register_handler(self, handler: Callable[[DomainEvent], None]) -> None:
        with self._lock:
            if handler not in self._handlers:
                self._handlers.append(handler)

    def _topic_for(self, event_type: str) -> str:
        settings = get_settings()
        return f"{settings.kafka_topic_prefix}.{event_type.lower()}"

    def _get_producer(self) -> Optional[KafkaProducer]:
        settings = get_settings()
        if not settings.kafka_enabled:
            return None
        if self._producer is None:
            try:
                self._producer = KafkaProducer(
                    bootstrap_servers=settings.kafka_bootstrap_servers.split(","),
                    value_serializer=lambda v: json.dumps(v).encode("utf-8"),
                    key_serializer=lambda k: k.encode("utf-8") if k else None,
                    acks="all",
                    retries=3,
                    request_timeout_ms=5000,
                )
            except Exception as exc:
                logger.warning("Kafka producer connection unavailable (%s); using local event fallback.", exc)
                return None
        return self._producer

    def publish(self, event: DomainEvent, dispatch_local: bool = True) -> bool:
        """Publish a structured DomainEvent to Kafka (or local fallback)."""
        with self._lock:
            self._local_events.append(event)

        published_to_kafka = False
        producer = self._get_producer()
        if producer is not None:
            topic = self._topic_for(event.event_type)
            try:
                future = producer.send(
                    topic,
                    key=event.interview_id,
                    value=event.model_dump(),
                )
                future.get(timeout=5)
                published_to_kafka = True
                logger.info(
                    "Published Kafka event",
                    extra={"extra_data": {"topic": topic, "event_id": event.event_id, "event_type": event.event_type}},
                )
            except KafkaError as exc:
                logger.error("Kafka publish error for event %s: %s", event.event_id, exc)
            except Exception as exc:
                logger.error("Unexpected Kafka error for event %s: %s", event.event_id, exc)

        if dispatch_local and (not published_to_kafka):
            for handler in list(self._handlers):
                try:
                    handler(event)
                except Exception as exc:
                    logger.error("Local event handler failed for %s: %s", event.event_id, exc)

        return published_to_kafka

    def recent_events(self) -> list[DomainEvent]:
        with self._lock:
            return list(self._local_events)

    def create_consumer(self, topics: list[str]) -> KafkaConsumer:
        settings = get_settings()
        return KafkaConsumer(
            *topics,
            bootstrap_servers=settings.kafka_bootstrap_servers.split(","),
            group_id=settings.kafka_consumer_group,
            auto_offset_reset="earliest",
            enable_auto_commit=False,
            value_deserializer=lambda m: json.loads(m.decode("utf-8")),
        )


event_bus = EventBus()
