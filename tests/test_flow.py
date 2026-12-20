"""End to end: store, ask pipeline, API, connector and Streamlit UI (fake embeddings and LLM)."""
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

import api
import connector
import llm
import service
import settings
import store
from helpers import make_pdf

client = TestClient(api.app)
APP = str(Path(__file__).parent.parent / "app.py")


def chunks(name, texts):
    return [{"text": t, "page": n, "paper": name} for n, t in enumerate(texts, start=1)]


def test_store_search_filter_replace_remove(fake_world):
    filler = [f"filler text number {n}" for n in range(20)]
    filler[13] = "never rebase commits that others use"
    store.add_chunks("a.pdf", chunks("a.pdf", filler))
    store.add_chunks("b.pdf", chunks("b.pdf", ["birds fly south"]))
    assert store.paper_details()[0] == {"name": "a.pdf", "pages": 20, "chunks": 20}
    assert any("rebase" in c["text"] for c in store.search("rebase rule"))  # keyword leg of hybrid
    assert {c["paper"] for c in store.search("anything", ["b.pdf"])} == {"b.pdf"}
    store.add_chunks("b.pdf", chunks("b.pdf", ["new text"]))  # re-upload replaces
    assert [c["text"] for c in store.search("new text", ["b.pdf"])] == ["new text"]
    store.remove_paper("a.pdf")
    assert store.list_papers() == ["b.pdf"]


def test_ask_returns_cited_deduplicated_sources_in_batches(fake_world, monkeypatch):
    service.add_paper("a.pdf", make_pdf(["cats sleep a lot", "dogs bark loudly"]))
    batches = []

    def fake_write(items, history=None):
        batches.append(len(items))
        return [f"answer to {i['question']}" for i in items]

    monkeypatch.setattr(llm, "write_answers", fake_write)
    reply = service.ask("\n".join(f"Do dogs bark {n}?" for n in range(12)))
    assert batches == [5, 5, 2]
    assert len(reply["parts"]) == 12 and all(p["answer"] for p in reply["parts"])
    keys = [(s["paper"], s["page"], s["text"]) for s in reply["sources"]]
    assert len(keys) == len(set(keys)) and keys[0][0] == "a.pdf"


def test_ask_edge_cases(fake_world, monkeypatch):
    def boom(*args, **kwargs):
        raise AssertionError("model must not be called")

    monkeypatch.setattr(llm, "get_model", boom)
    empty = service.ask("anything")  # nothing uploaded, so no LLM call
    assert empty["answer"] == llm.DONT_KNOW and empty["sources"] == []

    service.add_paper("a.pdf", make_pdf(["cats sleep"]))
    monkeypatch.setattr(llm, "write_answers", lambda items, history=None: ["", "ok"])
    parts = service.ask("Do cats sleep? Do cats purr?")["parts"]
    assert [p["answer"] for p in parts] == [service.NO_ANSWER, "ok"]


def test_api_upload_ask_delete_and_errors(fake_world, monkeypatch):
    files = {"file": ("a.pdf", make_pdf(["cats sleep", "dogs bark"]), "application/pdf")}
    assert client.post("/papers", files=files).json() == {"paper": "a.pdf", "chunks": 2}
    asked = client.post("/ask", json={"question": "do dogs bark?"}).json()
    assert "42" in asked["answer"] and asked["sources"][0]["paper"] == "a.pdf"
    assert client.delete("/papers/a.pdf").status_code == 200
    assert client.get("/papers").json() == {"papers": []}

    bad = {"file": ("bad.pdf", b"not a pdf", "application/pdf")}
    assert client.post("/papers", files=bad).status_code == 400
    assert client.post("/ask", json={"question": "  "}).status_code == 400
    monkeypatch.setattr(llm, "get_model", lambda: (_ for _ in ()).throw(RuntimeError("no keys")))
    service.add_paper("a.pdf", make_pdf(["cats sleep"]))
    reply = client.post("/ask", json={"question": "cats?"})
    assert (reply.status_code, reply.json()["detail"]) == (503, "no keys")


def test_connector_talks_to_api_and_passes_errors(fake_world, monkeypatch):
    class Http:  # routes requests.* calls into the in-process API
        def __getattr__(self, verb):
            def call(url, timeout=None, **kw):
                return getattr(client, verb)(url.replace("http://api", ""), **kw)
            return call

    monkeypatch.setattr(settings, "API_URL", "http://api")
    monkeypatch.setattr(connector, "requests", Http())
    assert connector.add_paper("paper #1.pdf", make_pdf(["hello world"])) >= 1
    assert [p["name"] for p in connector.list_papers()] == ["paper #1.pdf"]
    assert "42" in connector.ask("hello?", [])["answer"]
    connector.remove_paper("paper #1.pdf")  # '#' in a name must be URL-quoted
    assert connector.list_papers() == []
    with pytest.raises(RuntimeError, match="not a readable PDF"):
        connector.add_paper("bad.pdf", b"not a pdf")


def test_streamlit_app(monkeypatch):
    paper = {"name": "a.pdf", "pages": 3, "chunks": 5}
    source = {"paper": "a.pdf", "page": 2, "text": "t"}
    calls = []

    def fake_ask(question, papers, history=None):
        calls.append(history)
        if question == "boom?":
            raise RuntimeError("no keys")
        part = {"question": question, "answer": "hello there", "sources": [source]}
        return {"answer": "hello there", "sources": [source], "parts": [part]}

    monkeypatch.setattr(settings, "TYPING_DELAY", 0)
    monkeypatch.setattr(connector, "list_papers", lambda: [])
    empty = AppTest.from_file(APP).run()
    assert empty.chat_input[0].disabled  # nothing uploaded yet

    monkeypatch.setattr(connector, "list_papers", lambda: [paper])
    monkeypatch.setattr(connector, "ask", fake_ask)
    app = AppTest.from_file(APP).run()
    app.chat_input[0].set_value("first?").run()
    app.chat_input[0].set_value("boom?").run()
    assert not app.exception
    assert app.chat_message[1].markdown[0].value.strip() == "hello there"
    assert "no keys" in app.chat_message[3].markdown[0].value  # error shown, app survives
    assert [t["role"] for t in calls[1]] == ["user", "assistant"]  # history sent on 2nd ask
