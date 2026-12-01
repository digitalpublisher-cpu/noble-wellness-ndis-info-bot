"""Simple keyword-overlap retrieval over knowledge_base.json.

No external services, no embeddings, no paid APIs. A chunk scores
higher when the user's words overlap with its keywords (weighted x2)
and its text. Returns the top matching chunks, best first.
"""

import json
import math
import re
from pathlib import Path

STOPWORDS = {
    "a", "an", "the", "and", "or", "but", "if", "then", "else", "when",
    "while", "of", "at", "by", "for", "with", "about", "against",
    "between", "into", "through", "during", "before", "after", "above",
    "below", "to", "from", "up", "down", "in", "out", "on", "off",
    "over", "under", "again", "further", "once", "here", "there",
    "all", "any", "both", "each", "few", "more", "most", "other",
    "some", "such", "no", "nor", "not", "only", "own", "same", "so",
    "than", "too", "very", "can", "could", "will", "would", "should",
    "shall", "may", "might", "must", "do", "does", "did", "is", "am",
    "are", "was", "were", "be", "been", "being", "have", "has", "had",
    "having", "i", "me", "my", "we", "our", "you", "your", "he", "she",
    "it", "its", "they", "them", "their", "this", "that", "these",
    "those", "what", "which", "who", "whom", "how", "why", "is", "am",
    "please", "tell", "know", "like", "get", "want", "need", "help",
}

_WORD_RE = re.compile(r"[a-z0-9]+")


def tokenize(text: str) -> set:
    """Lowercase words, minus stopwords."""
    words = set(_WORD_RE.findall(text.lower()))
    return {w for w in words if w not in STOPWORDS and len(w) > 2}


def load_kb(path: str | Path = None) -> dict:
    """Load the knowledge base JSON next to this file by default."""
    if path is None:
        path = Path(__file__).with_name("knowledge_base.json")
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def retrieve(query: str, kb: dict, top_n: int = 3) -> list:
    """Return the top_n chunks whose keywords/text overlap the query.

    Score: each matching query word contributes a weight based on how
    rare it is across chunks (distinctive words like "groceries" count
    more than common ones like "pay"), doubled when the word is in the
    chunk's keywords. Chunks with a score of 0 are not returned.
    """
    query_words = tokenize(query)
    if not query_words:
        return []

    chunks = kb.get("chunks", [])
    total = len(chunks) or 1
    chunk_tokens = []
    for chunk in chunks:
        tokens = tokenize(" ".join(chunk.get("keywords", [])))
        tokens |= tokenize(chunk.get("text", ""))
        chunk_tokens.append(tokens)

    weights = {}
    for word in query_words:
        doc_freq = sum(1 for tokens in chunk_tokens if word in tokens) or 1
        weights[word] = 1.0 + math.log(total / doc_freq)

    scored = []
    for chunk in chunks:
        keyword_words = tokenize(" ".join(chunk.get("keywords", [])))
        text_words = tokenize(chunk.get("text", ""))
        score = 0.0
        for word in query_words:
            if word in keyword_words:
                score += 2 * weights[word]
            if word in text_words:
                score += weights[word]
        if score > 0:
            scored.append((score, chunk))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [chunk for _, chunk in scored[:top_n]]
