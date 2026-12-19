import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding
from langchain_core.language_models.fake_chat_models import FakeListChatModel

import llm
import settings
import store


@pytest.fixture
def fake_world(monkeypatch, tmp_path):
    monkeypatch.setattr(settings, "CHROMA_DIR", str(tmp_path / "chroma"))
    monkeypatch.setattr(settings, "API_URL", "")
    monkeypatch.setattr(store, "embedder", DeterministicFakeEmbedding(size=32))
    fake_model = FakeListChatModel(responses=["The answer is 42 [a.pdf, page 1]"])
    monkeypatch.setattr(llm, "get_model", lambda: fake_model)
