import asyncio

import httpx
import pytest

from app.main import create_app

from .conftest import make_docx

DOCX = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


@pytest.fixture
async def client(settings, provider):
    app = create_app(settings, provider)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        c.app = app
        yield c


async def wait_job(client, job_id):
    for _ in range(50):
        job = (await client.get(f"/v2/jobs/{job_id}")).json()
        if job["status"] in ("completed", "failed"):
            return job
        await asyncio.sleep(0.02)
    raise AssertionError("job did not finish")


async def test_full_flow(client):
    solution = make_docx("1. V/F ...\n2. ...\n3. ...")
    created = await client.post("/v2/exams", files={"file": ("solucion.docx", solution, DOCX)})
    assert created.status_code == 201
    exam = created.json()
    assert exam["questions_detected"] == 3 and exam["total_points"] == 10

    student = make_docx("respuestas de Ana")
    started = await client.post(f"/v2/exams/{exam['exam_id']}/gradings", files=[("files", ("ana.docx", student, DOCX))])
    assert started.status_code == 202
    job = await wait_job(client, started.json()["job_id"])
    assert job["status"] == "completed"
    result = job["results"][0]
    assert result["student_name"] == "ana.docx"

    pdf = await client.post("/v2/reports", json=result)
    assert pdf.status_code == 200
    assert pdf.content.startswith(b"%PDF")

    [summary] = (await client.get("/v2/jobs")).json()
    assert summary["job_id"] == job["job_id"]
    assert summary["exam_filename"] == "solucion.docx"
    assert summary["students"] == 1


async def test_rejects_fake_pdf(client):
    response = await client.post("/v2/exams", files={"file": ("x.pdf", b"MZ not a pdf", "application/pdf")})
    assert response.status_code == 422


async def test_rejects_unsupported_extension(client):
    response = await client.post("/v2/exams", files={"file": ("x.exe", b"%PDF", "application/octet-stream")})
    assert response.status_code == 422


async def test_rejects_oversized_upload(client):
    big = b"%PDF" + b"0" * (2 * 1024 * 1024)
    response = await client.post("/v2/exams", files={"file": ("big.pdf", big, "application/pdf")})
    assert response.status_code == 413


async def test_unknown_exam_404(client):
    response = await client.post("/v2/exams/nope/gradings", files=[("files", ("a.docx", make_docx("x"), DOCX))])
    assert response.status_code == 404


async def test_cors_not_wildcard(client):
    response = await client.options(
        "/health", headers={"Origin": "https://evil.example", "Access-Control-Request-Method": "GET"}
    )
    assert response.headers.get("access-control-allow-origin") != "*"


async def test_health_reports_provider(client):
    body = (await client.get("/health")).json()
    assert body["llm"]["provider"] == "fake"


class FakeClaude:
    """Stands in for AnthropicProvider: `verify` fails for the key "bad"."""

    name = "anthropic"

    def __init__(self, api_key: str, model: str):
        self.api_key, self.model = api_key, model

    async def verify(self):
        from app.llm import LLMError

        if self.api_key == "bad":
            raise LLMError("La API key de Anthropic no es válida")

    async def health(self):
        return "configured"


@pytest.fixture
def fake_claude(monkeypatch):
    built = []

    def factory(settings, api_key, model):
        built.append(FakeClaude(api_key, model))
        return built[-1]

    monkeypatch.setattr("app.main.build_anthropic_provider", factory)
    return built


async def test_switch_to_anthropic_and_back(client, fake_claude):
    response = await client.put("/v2/llm/anthropic", json={"api_key": "sk-ant-test", "model": "claude-sonnet-5-5"})
    assert response.status_code == 200
    body = response.json()
    assert body == {"provider": "anthropic", "model": "claude-sonnet-5-5", "status": "configured", "override": True}
    assert "sk-ant-test" not in response.text
    assert fake_claude[0].api_key == "sk-ant-test"

    health = (await client.get("/health")).json()
    assert health["llm"]["provider"] == "anthropic"
    assert "sk-ant-test" not in str(health)

    reset = (await client.delete("/v2/llm/anthropic")).json()
    assert reset["provider"] == "fake" and reset["override"] is False


async def test_invalid_key_keeps_current_provider(client, fake_claude):
    response = await client.put("/v2/llm/anthropic", json={"api_key": "bad"})
    assert response.status_code == 400
    assert "no es válida" in response.json()["detail"]
    assert (await client.get("/health")).json()["llm"]["provider"] == "fake"


async def test_rejects_empty_key_and_unknown_model(client, fake_claude):
    assert (await client.put("/v2/llm/anthropic", json={"api_key": "  "})).status_code == 422
    unknown = await client.put("/v2/llm/anthropic", json={"api_key": "sk-ant-x", "model": "gpt-4o"})
    assert unknown.status_code == 422
    assert fake_claude == []


async def test_grade_more_students_with_stored_solution(client):
    solution = make_docx("1. V/F ...\n2. ...\n3. ...")
    exam = (await client.post("/v2/exams", files={"file": ("solucion.docx", solution, DOCX)})).json()

    for name in ("ana.docx", "luis.docx"):  # two batches, the solution is uploaded once
        files = [("files", (name, make_docx(f"respuestas de {name}"), DOCX))]
        started = await client.post(f"/v2/exams/{exam['exam_id']}/gradings", files=files)
        assert started.status_code == 202
        assert (await wait_job(client, started.json()["job_id"]))["status"] == "completed"

    [listed] = (await client.get("/v2/exams")).json()
    assert listed["exam_id"] == exam["exam_id"]
    assert listed["filename"] == "solucion.docx"
    assert listed["students_graded"] == 2


async def test_exam_results_latest_grade_per_student(client):
    exam = (
        await client.post("/v2/exams", files={"file": ("solucion.docx", make_docx("1. ...\n2. ...\n3. ..."), DOCX)})
    ).json()
    for name in ("ana.docx", "luis.docx", "ana.docx"):  # ana is graded twice
        files = [("files", (name, make_docx(f"respuestas de {name}"), DOCX))]
        started = await client.post(f"/v2/exams/{exam['exam_id']}/gradings", files=files)
        await wait_job(client, started.json()["job_id"])

    body = (await client.get(f"/v2/exams/{exam['exam_id']}/results")).json()
    assert body["filename"] == "solucion.docx"
    assert [s["student_name"] for s in body["students"]] == ["ana.docx", "luis.docx"]
    assert body["superseded"] == 1
    assert {"job_id", "graded_at", "questions_feedback"} <= body["students"][0].keys()

    every = (await client.get(f"/v2/exams/{exam['exam_id']}/results", params={"all": "true"})).json()
    assert len(every["students"]) == 3 and every["superseded"] == 0

    assert (await client.get("/v2/exams/missing/results")).status_code == 404


async def test_students_graded_counts_each_student_once(client):
    exam = (
        await client.post("/v2/exams", files={"file": ("solucion.docx", make_docx("1. ...\n2. ...\n3. ..."), DOCX)})
    ).json()
    for _ in range(2):  # same student graded twice
        files = [("files", ("ana.docx", make_docx("respuestas"), DOCX))]
        started = await client.post(f"/v2/exams/{exam['exam_id']}/gradings", files=files)
        await wait_job(client, started.json()["job_id"])
    [listed] = (await client.get("/v2/exams")).json()
    assert listed["students_graded"] == 1
