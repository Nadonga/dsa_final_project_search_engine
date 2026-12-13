class InvertedIndex:
    """Maps each token to {doc_id: term_frequency} and tracks document lengths."""

    def __init__(self) -> None:
        self.index: dict[str, dict[str, int]] = {}
        self.doc_lengths: dict[str, int] = {}

    def add_document(self, doc_id: str, tokens: list[str]) -> None:
        """Index tokens from a single document."""
        self.doc_lengths[doc_id] = len(tokens)

        for token in tokens:
            if token not in self.index:
                self.index[token] = {}
            self.index[token][doc_id] = self.index[token].get(doc_id, 0) + 1

    def build(self, documents: dict[str, list[str]]) -> None:
        """Build the index from {doc_id: tokens}."""
        self.index.clear()
        self.doc_lengths.clear()
        for doc_id, tokens in documents.items():
            self.add_document(doc_id, tokens)

    def get_postings(self, term: str) -> dict[str, int]:
        """Return {doc_id: frequency} for a normalized term."""
        return self.index.get(term, {})

    def vocabulary(self) -> list[str]:
        """Return all indexed unique words."""
        return list(self.index.keys())


if __name__ == "__main__":
    sample_docs = {
        "doc1.txt": ["array", "list", "array", "stack"],
        "doc2.txt": ["queue", "array", "tree"],
    }
    inv = InvertedIndex()
    inv.build(sample_docs)
    print("Postings for 'array':", inv.get_postings("array"))
    print("Total unique words:", len(inv.vocabulary()))