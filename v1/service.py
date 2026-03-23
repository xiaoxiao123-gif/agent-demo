from collections import defaultdict, Counter
from core.tokenizer import tokenize

# 倒排索引
inverted_index = defaultdict(dict)

# 文档存储
doc_store = {}


def add_document(doc_id: str, title: str, text: str):
    full_text = title + " " + text
    tokens = tokenize(full_text)

    counter = Counter(tokens)

    for token, freq in counter.items():
        inverted_index[token][doc_id] = freq

    doc_store[doc_id] = {
        "title": title,
        "text": text
    }


def search(query: str):
    tokens = tokenize(query)
    doc_scores = defaultdict(float)

    for token in tokens:
        postings = inverted_index.get(token, {})
        for doc_id, freq in postings.items():
            doc_scores[doc_id] += freq

    results = sorted(doc_scores.items(), key=lambda x: x[1], reverse=True)

    return results


def build_snippet(text: str, query: str):
    text_lower = text.lower()
    query_lower = query.lower()

    idx = text_lower.find(query_lower)
    if idx == -1:
        return text[:100]

    start = max(0, idx - 30)
    end = min(len(text), idx + 30)

    return text[start:end]