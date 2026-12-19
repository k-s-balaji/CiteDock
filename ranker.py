import math
import re
from functools import lru_cache

STOP = {
    "the", "and", "for", "are", "was", "were", "with", "that", "this", "these",
    "those", "from", "have", "has", "had", "not", "but", "you", "your", "what",
    "which", "who", "whom", "how", "why", "when", "where", "does", "did", "can",
    "could", "should", "would", "will", "about", "into", "than", "then", "them",
    "they", "their", "there", "here", "also", "its", "one", "any", "all", "some",
    "more", "most", "other", "such", "only", "very", "use", "used", "using",
    "between", "each", "both", "over", "under", "out", "off", "tell", "give",
    "explain", "describe", "paper", "papers", "pdf", "book",
    "simply", "simple", "simpler", "simplify", "easier", "plainly",
    "clearly", "briefly", "rephrase", "clarify", "summarize", "elaborate",
}


def words(text):
    found = re.findall(r"[a-z0-9]+", text.lower())
    return [word for word in found if len(word) > 2 and word not in STOP]


@lru_cache(maxsize=50000)
def chunk_words(text):
    return frozenset(words(text))


def keyword_rank(question, chunks, k):
    wanted = set(words(question))
    if not wanted or not chunks:
        return []
    sets = [chunk_words(chunk["text"]) for chunk in chunks]
    weight = {}
    for word in wanted:
        count = sum(1 for found in sets if word in found)
        if count:
            weight[word] = math.log(1 + len(chunks) / count)
    scored = []
    for chunk, found in zip(chunks, sets):
        score = sum(weight[word] for word in weight if word in found)
        if score > 0:
            scored.append((score, chunk))
    scored.sort(key=lambda item: item[0], reverse=True)
    return [chunk for score, chunk in scored[:k]]


def merge(lists, k):
    points = {}
    keep = {}
    for results in lists:
        for rank, chunk in enumerate(results):
            key = (chunk["paper"], chunk["page"], chunk["text"])
            points[key] = points.get(key, 0) + 1 / (60 + rank)
            keep[key] = chunk
    order = sorted(points, key=lambda key: points[key], reverse=True)
    return [keep[key] for key in order[:k]]
