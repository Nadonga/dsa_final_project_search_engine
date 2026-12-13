from inverted_index import InvertedIndex
from tokenizer import tokenize


def rank_documents(
    query: str,
    index: InvertedIndex,
    top_k: int = 10,
) -> list[tuple[str, float, int]]:
    """
    Rank documents for single-word or multi-word queries.
    Returns list of (doc_id, score, matched_terms_count) sorted descending.
    """
    terms = tokenize(query)
    if not terms:
        return []

    unique_terms = list(dict.fromkeys(terms))
    scores: dict[str, float] = {}
    matched_counts: dict[str, int] = {}

    for term in unique_terms:
        postings = index.get_postings(term)
        for doc_id, tf in postings.items():
            scores[doc_id] = scores.get(doc_id, 0.0) + float(tf)
            matched_counts[doc_id] = matched_counts.get(doc_id, 0) + 1

    # Give a boost when a document matches multiple distinct query terms
    if len(unique_terms) > 1:
        for doc_id, count in matched_counts.items():
            coverage_ratio = count / len(unique_terms)
            scores[doc_id] += coverage_ratio * 2.0

    ranked = sorted(
        ((doc_id, round(score, 4), matched_counts[doc_id]) for doc_id, score in scores.items()),
        key=lambda item: (-item[1], -item[2], item[0]),
    )
    return ranked[:top_k]


if __name__ == "__main__":
    sample_docs = {
        "doc1.txt": ["hash", "table", "hash", "collision"],
        "doc2.txt": ["hash", "array", "tree"],
        "doc3.txt": ["array", "list"],
    }
    inv = InvertedIndex()
    inv.build(sample_docs)

    print("Single word ('hash'):", rank_documents("hash", inv))
    print("Multi word ('hash array'):", rank_documents("hash array", inv))