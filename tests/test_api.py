from fastapi.testclient import TestClient

import api
import llm
from helpers import make_pdf

client = TestClient(api.app)


def upload(name, texts):
    files = {"file": (name, make_pdf(texts), "application/pdf")}
    return client.post("/papers", files=files)


def test_health():
    assert client.get("/health").json() == {"status": "ok"}


def test_upload_list_ask_delete(fake_world):
    reply = upload("a.pdf", ["cats sleep", "dogs bark"])
    assert reply.status_code == 200
    assert reply.json()["paper"] == "a.pdf"
    assert client.get("/papers").json() == {"papers": [{"name": "a.pdf", "pages": 2, "chunks": 2}]}
    body = {"question": "do dogs bark?", "history": [{"role": "user", "text": "hi"}]}
    asked = client.post("/ask", json=body)
    assert asked.status_code == 200
    assert asked.json()["parts"][0]["question"] == "do dogs bark?"
    assert "42" in asked.json()["answer"]
    assert asked.json()["sources"][0]["paper"] == "a.pdf"
    assert client.delete("/papers/a.pdf").status_code == 200
    assert client.get("/papers").json() == {"papers": []}


def test_bad_pdf_gives_400(fake_world):
    files = {"file": ("bad.pdf", b"not a pdf", "application/pdf")}
    reply = client.post("/papers", files=files)
    assert reply.status_code == 400


def test_empty_question_gives_400(fake_world):
    reply = client.post("/ask", json={"question": "   "})
    assert reply.status_code == 400


def test_missing_keys_give_503(fake_world, monkeypatch):
    upload("a.pdf", ["cats sleep"])

    def broken():
        raise RuntimeError("no keys")

    monkeypatch.setattr(llm, "get_model", broken)
    reply = client.post("/ask", json={"question": "cats?"})
    assert reply.status_code == 503
    assert reply.json()["detail"] == "no keys"
