import store


def make_chunks(name, texts):
    chunks = []
    for number, text in enumerate(texts, start=1):
        chunks.append({"text": text, "page": number, "paper": name})
    return chunks


def test_add_and_list(fake_world):
    store.add_chunks("a.pdf", make_chunks("a.pdf", ["cats sleep", "dogs bark"]))
    store.add_chunks("b.pdf", make_chunks("b.pdf", ["birds fly"]))
    assert store.list_papers() == ["a.pdf", "b.pdf"]


def test_paper_details_count_pages_and_parts(fake_world):
    store.add_chunks("a.pdf", make_chunks("a.pdf", ["cats sleep", "dogs bark"]))
    details = store.paper_details()
    assert details == [{"name": "a.pdf", "pages": 2, "chunks": 2}]


def test_search_finds_matching_text(fake_world):
    store.add_chunks("a.pdf", make_chunks("a.pdf", ["cats sleep", "dogs bark"]))
    found = store.search("dogs bark")
    assert found[0]["text"] == "dogs bark"
    assert found[0]["page"] == 2
    assert found[0]["paper"] == "a.pdf"


def test_keyword_search_finds_exact_word(fake_world):
    texts = [f"filler text number {number}" for number in range(20)]
    texts[13] = "never rebase commits that others use"
    store.add_chunks("a.pdf", make_chunks("a.pdf", texts))
    found = store.search("rebase rule")
    assert any("rebase" in item["text"] for item in found)


def test_search_only_chosen_paper(fake_world):
    store.add_chunks("a.pdf", make_chunks("a.pdf", ["cats sleep"]))
    store.add_chunks("b.pdf", make_chunks("b.pdf", ["birds fly"]))
    found = store.search("cats sleep", ["b.pdf"])
    assert len(found) == 1
    assert found[0]["paper"] == "b.pdf"


def test_search_two_papers_gives_both(fake_world):
    store.add_chunks("a.pdf", make_chunks("a.pdf", ["cats sleep"]))
    store.add_chunks("b.pdf", make_chunks("b.pdf", ["birds fly"]))
    found = store.search("anything", ["a.pdf", "b.pdf"])
    papers = {item["paper"] for item in found}
    assert papers == {"a.pdf", "b.pdf"}


def test_adding_same_paper_again_replaces_it(fake_world):
    store.add_chunks("a.pdf", make_chunks("a.pdf", ["cats sleep", "dogs bark"]))
    store.add_chunks("a.pdf", make_chunks("a.pdf", ["new text"]))
    found = store.search("new text", ["a.pdf"])
    assert len(found) == 1


def test_progress_is_reported_in_batches(fake_world, monkeypatch):
    monkeypatch.setattr(store.settings, "EMBED_BATCH", 2)
    seen = []
    chunks = make_chunks("a.pdf", ["one", "two", "three", "four", "five"])
    store.add_chunks("a.pdf", chunks, lambda done, total: seen.append((done, total)))
    assert seen == [(2, 5), (4, 5), (5, 5)]


def test_remove_paper(fake_world):
    store.add_chunks("a.pdf", make_chunks("a.pdf", ["cats sleep"]))
    store.remove_paper("a.pdf")
    assert store.list_papers() == []


def test_empty_store(fake_world):
    assert store.list_papers() == []
    assert store.search("anything") == []
