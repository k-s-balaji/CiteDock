import ranker


def chunk(text, page=1, paper="a.pdf"):
    return {"text": text, "page": page, "paper": paper}


def test_words_drop_small_and_common_words():
    assert ranker.words("What is the golden rule of rebasing?") == ["golden", "rule", "rebasing"]


def test_keyword_rank_puts_matching_chunk_first():
    chunks = [chunk("cats sleep a lot"), chunk("never rebase public commits", 2), chunk("dogs bark", 3)]
    found = ranker.keyword_rank("rule about rebase commits", chunks, 2)
    assert found[0]["page"] == 2


def test_keyword_rank_no_match_gives_empty():
    assert ranker.keyword_rank("zebra", [chunk("cats sleep")], 3) == []


def test_keyword_rank_question_without_useful_words():
    assert ranker.keyword_rank("what is it?", [chunk("cats sleep")], 3) == []


def test_merge_removes_duplicates_and_keeps_shared_first():
    one = chunk("one", 1)
    two = chunk("two", 2)
    three = chunk("three", 3)
    merged = ranker.merge([[one, two], [three, two]], 5)
    assert len(merged) == 3
    assert merged[0]["text"] == "two"


def test_merge_respects_limit():
    items = [chunk(str(number), number) for number in range(10)]
    assert len(ranker.merge([items], 4)) == 4
