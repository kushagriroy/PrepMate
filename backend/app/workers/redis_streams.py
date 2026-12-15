import json
import uuid
from collections import deque
from dataclasses import dataclass
from threading import Lock
from typing import Any, Optional

import redis
from redis.exceptions import ResponseError

from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger(__name__)


@dataclass
class StreamMessage:
    message_id: str
    payload: dict[str, Any]


class RedisStreamQueue:
    """
    Redis Streams job queue with consumer groups, XACK, and dead-letter stream.
    Falls back cleanly to an in-memory stream when REDIS_ENABLED=false.
    """

    def __init__(self) -> None:
        self._client: Optional[redis.Redis] = None
        self._mem_stream: deque[StreamMessage] = deque()
        self._mem_pending: dict[str, StreamMessage] = {}
        self._mem_dlq: list[dict[str, Any]] = []
        self._lock = Lock()

    def _get_client(self) -> Optional[redis.Redis]:
        settings = get_settings()
        if not settings.redis_enabled:
            return None
        if self._client is None:
            try:
                client = redis.Redis.from_url(settings.redis_url, decode_responses=True, socket_timeout=5)
                client.ping()
                self._client = client
            except Exception as exc:
                logger.warning("Redis connection failed (%s); using in-memory stream fallback.", exc)
                return None
        return self._client

    def ensure_consumer_group(self) -> None:
        settings = get_settings()
        client = self._get_client()
        if client is None:
            return
        try:
            client.xgroup_create(
                name=settings.redis_job_stream,
                groupname=settings.redis_consumer_group,
                id="0",
                mkstream=True,
            )
        except ResponseError as exc:
            if "BUSYGROUP" not in str(exc):
                raise

    def enqueue_job(self, job_payload: dict[str, Any]) -> str:
        settings = get_settings()
        client = self._get_client()
        serialized = {"data": json.dumps(job_payload)}
        if client is not None:
            self.ensure_consumer_group()
            msg_id = client.xadd(settings.redis_job_stream, serialized)
            return str(msg_id)

        msg_id = f"mem-{uuid.uuid4().hex[:12]}"
        with self._lock:
            self._mem_stream.append(StreamMessage(message_id=msg_id, payload=job_payload))
        return msg_id

    def consume_batch(self, consumer_name: str, count: int = 10, block_ms: int = 2000) -> list[StreamMessage]:
        settings = get_settings()
        client = self._get_client()
        if client is not None:
            self.ensure_consumer_group()
            records = client.xreadgroup(
                groupname=settings.redis_consumer_group,
                consumername=consumer_name,
                streams={settings.redis_job_stream: ">"},
                count=count,
                block=block_ms,
            )
            messages: list[StreamMessage] = []
            for _stream_name, entries in records:
                for msg_id, fields in entries:
                    payload = json.loads(fields.get("data", "{}"))
                    messages.append(StreamMessage(message_id=str(msg_id), payload=payload))
            return messages

        messages = []
        with self._lock:
            while self._mem_stream and len(messages) < count:
                msg = self._mem_stream.popleft()
                self._mem_pending[msg.message_id] = msg
                messages.append(msg)
        return messages

    def ack_message(self, message_id: str) -> None:
        settings = get_settings()
        client = self._get_client()
        if client is not None:
            client.xack(settings.redis_job_stream, settings.redis_consumer_group, message_id)
            return
        with self._lock:
            self._mem_pending.pop(message_id, None)

    def send_to_dlq(self, payload: dict[str, Any], error_message: str) -> str:
        settings = get_settings()
        dlq_record = {"payload": payload, "error_message": error_message}
        client = self._get_client()
        if client is not None:
            msg_id = client.xadd(settings.redis_dlq_stream, {"data": json.dumps(dlq_record)})
            return str(msg_id)

        with self._lock:
            self._mem_dlq.append(dlq_record)
        return f"mem-dlq-{len(self._mem_dlq)}"

    def get_dlq_records(self) -> list[dict[str, Any]]:
        settings = get_settings()
        client = self._get_client()
        if client is not None:
            entries = client.xrange(settings.redis_dlq_stream, count=100)
            return [json.loads(fields.get("data", "{}")) for _mid, fields in entries]
        with self._lock:
            return list(self._mem_dlq)


redis_stream_queue = RedisStreamQueue()
