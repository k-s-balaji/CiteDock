import pytest
from fastapi.testclient import TestClient

import api
import connector
import settings
from helpers import make_pdf

BASE = "http://api:8000"


class FakeRequests:
    def __init__(self):
        self.client = TestClient(api.app)

    def post(self, url, **kwargs):
        kwargs.pop("timeout", None)
        return self.client.post(url.replace(BASE, ""), **kwargs)

    def get(self, url, **kwargs):
        kwargs.pop("timeout", None)
        return self.client.get(url.replace(BASE, ""), **kwargs)

    def delete(self, url, **kwargs):
        kwargs.pop("timeout", None)
        return self.client.delete(url.replace(BASE, ""), **kwargs)


def names():
    return [item["name"] for item in connector.list_papers()]


def test_direct_mode(fake_world):
    connector.add_paper("a.pdf", make_pdf(["hello world"]))
    assert names() == ["a.pdf"]
    reply = connector.ask("hello?", [])
    assert "42" in reply["answer"]
    connector.remove_paper("a.pdf")
    assert names() == []


def test_api_mode(fake_world, monkeypatch):
    monkeypatch.setattr(settings, "API_URL", BASE)
    monkeypatch.setattr(connector, "requests", FakeRequests())
    count = connector.add_paper("my paper.pdf", make_pdf(["hello world"]))
    assert count >= 1
    assert names() == ["my paper.pdf"]
    reply = connector.ask("hello?", [])
    assert "42" in reply["answer"]
    connector.remove_paper("my paper.pdf")
    assert names() == []


def test_api_error_message_is_passed(fake_world, monkeypatch):
    monkeypatch.setattr(settings, "API_URL", BASE)
    monkeypatch.setattr(connector, "requests", FakeRequests())
    with pytest.raises(RuntimeError) as error:
        connector.add_paper("bad.pdf", b"not a pdf")
    assert "not a readable PDF" in str(error.value)
