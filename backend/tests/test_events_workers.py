from app.events.kafka_bus import event_bus
from app.models.interview import Interview
from app.models.processing_job import ProcessingJob
from app.models.user import User
from app.core.security import hash_password
from app.schemas.events import DomainEvent
from app.workers.ml_worker import dispatch_domain_event_to_jobs, process_job_message
from app.workers.redis_streams import redis_stream_queue


def test_kafka_dispatch_idempotency_and_dlq_retries(db_session):
    user = User(
        name="Worker Test",
        email="worker@example.com",
        password_hash=hash_password("Pass1234!"),
    )
    db_session.add(user)
    db_session.flush()

    interview = Interview(
        user_id=user.id,
        interview_type="technical",
        difficulty="intermediate",
        domain="Python",
        num_questions=1,
        status="submitted",
    )
    db_session.add(interview)
    db_session.commit()

    # 1. Dispatch event -> creates 1 ProcessingJob
    event = DomainEvent(
        event_type="InterviewSubmitted",
        interview_id=interview.id,
        user_id=user.id,
        payload={"domain": "Python"},
    )
    event_bus.publish(event, dispatch_local=False)
    assert any(e.event_id == event.event_id for e in event_bus.recent_events())

    job_ids_1 = dispatch_domain_event_to_jobs(event, db=db_session)
    job_ids_2 = dispatch_domain_event_to_jobs(event, db=db_session)
    assert job_ids_1 == job_ids_2

    # Drain queue once
    msg_batch = redis_stream_queue.consume_batch("test-worker", count=10, block_ms=10)
    assert len(msg_batch) >= 1
    first_msg = msg_batch[0]

    # Execute and confirm idempotent second execution skips
    status_1 = process_job_message(first_msg.payload, db=db_session)
    assert status_1 == "completed"
    status_2 = process_job_message(first_msg.payload, db=db_session)
    assert status_2 == "skipped_idempotent"

    # 2. Failure -> retry -> DLQ after max retries (3)
    fail_event_id = "fail-event-123"
    fail_payload = {
        "event_id": fail_event_id,
        "job_type": "report_generation",
        "interview_id": interview.id,
        "payload": {},
    }

    def always_fail(*_args, **_kwargs):
        raise RuntimeError("Simulated ML worker crash")

    assert process_job_message(fail_payload, db=db_session, executor_override=always_fail) == "retrying"
    assert process_job_message(fail_payload, db=db_session, executor_override=always_fail) == "retrying"
    assert process_job_message(fail_payload, db=db_session, executor_override=always_fail) == "dead_lettered"

    dlq_job = (
        db_session.query(ProcessingJob)
        .filter(ProcessingJob.event_id == fail_event_id)
        .first()
    )
    assert dlq_job is not None
    assert dlq_job.status == "dead_lettered"
    assert dlq_job.retry_count == 3
    assert len(redis_stream_queue.get_dlq_records()) >= 1
