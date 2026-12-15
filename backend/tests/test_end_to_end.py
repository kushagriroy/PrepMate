import io
import wave


def _wav_bytes() -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(8000)
        wf.writeframes(b"\x01\x00" * 1600)
    return buf.getvalue()


def test_complete_interview_lifecycle_e2e(client):
    # 1. Register user
    reg = client.post(
        "/api/v1/auth/register",
        json={"name": "E2E Candidate", "email": "e2e@example.com", "password": "StrongPassword1!"},
    )
    assert reg.status_code == 201
    headers = {"Authorization": f"Bearer {reg.json()['access_token']}"}

    # 2. Create interview
    create_res = client.post(
        "/api/v1/interviews",
        headers=headers,
        json={
            "interview_type": "technical",
            "difficulty": "intermediate",
            "domain": "Backend Development",
            "num_questions": 2,
        },
    )
    assert create_res.status_code == 201
    interview = create_res.json()
    iv_id = interview["id"]
    questions = interview["questions"]
    assert len(questions) == 2

    # 3. Start interview
    start_res = client.post(f"/api/v1/interviews/{iv_id}/start", headers=headers)
    assert start_res.status_code == 200
    assert start_res.json()["status"] == "in_progress"

    # 4. Submit text answer for Q1
    ans_res = client.post(
        f"/api/v1/interviews/{iv_id}/answers",
        headers=headers,
        json={
            "question_id": questions[0]["id"],
            "answer_text": (
                "Kafka partitions events across topics for durable distribution, whereas Redis Streams "
                "uses consumer groups and XACK acknowledgements for background job queues with dead-letter queues."
            ),
        },
    )
    assert ans_res.status_code == 202

    # 5. Upload voice WAV answer for Q2
    audio_res = client.post(
        f"/api/v1/interviews/{iv_id}/audio",
        headers=headers,
        data={"question_id": questions[1]["id"]},
        files={"file": ("response.wav", _wav_bytes(), "audio/wav")},
    )
    assert audio_res.status_code == 202
    assert audio_res.json()["audio_url"].startswith("local://audio/")

    # Verify saved answers endpoint for resume-interview flow
    saved_ans_res = client.get(f"/api/v1/interviews/{iv_id}/answers", headers=headers)
    assert saved_ans_res.status_code == 200
    assert len(saved_ans_res.json()) == 2

    # 6. Trigger adaptive follow-up question
    next_q = client.post(f"/api/v1/interviews/{iv_id}/next-question", headers=headers)
    assert next_q.status_code == 201
    assert next_q.json()["is_followup"] is True
    assert next_q.json()["sequence_number"] == 3

    # 7. Submit interview
    sub_res = client.post(f"/api/v1/interviews/{iv_id}/submit", headers=headers)
    assert sub_res.status_code == 202

    # 8. Poll processing status
    status_res = client.get(f"/api/v1/interviews/{iv_id}/status", headers=headers)
    assert status_res.status_code == 200
    status_data = status_res.json()
    assert status_data["interview_status"] == "completed"
    assert status_data["report_ready"] is True

    # 9. Retrieve report JSON & PDF
    rep_res = client.get(f"/api/v1/interviews/{iv_id}/report", headers=headers)
    assert rep_res.status_code == 200
    rep_data = rep_res.json()
    assert rep_data["overall_score"] > 0
    assert len(rep_data["report_data"]["question_evaluations"]) == 3

    pdf_res = client.get(f"/api/v1/interviews/{iv_id}/report/pdf", headers=headers)
    assert pdf_res.status_code == 200
    assert pdf_res.headers["content-type"] == "application/pdf"
    assert pdf_res.content.startswith(b"%PDF")

    # 10. Dashboard & performance analytics reflect real interview
    dash_res = client.get("/api/v1/analytics/dashboard", headers=headers)
    assert dash_res.status_code == 200
    assert dash_res.json()["total_interviews_completed"] == 1
    assert dash_res.json()["average_score"] == rep_data["overall_score"]

    perf_res = client.get("/api/v1/analytics/performance", headers=headers)
    assert perf_res.status_code == 200
    assert len(perf_res.json()["score_trend"]) == 1

    # 11. Server-side paginated history & deletion
    hist_res = client.get("/api/v1/interviews?page=1&page_size=5&category=technical", headers=headers)
    assert hist_res.status_code == 200
    assert hist_res.json()["total"] == 1

    del_res = client.delete(f"/api/v1/interviews/{iv_id}", headers=headers)
    assert del_res.status_code == 204
    assert client.get(f"/api/v1/interviews/{iv_id}", headers=headers).status_code == 404
