class TrieNode:
    """Single node in a prefix tree (Trie)."""

    def __init__(self) -> None:
        self.children: dict[str, "TrieNode"] = {}
        self.is_end_of_word: bool = False


class AutocompleteTrie:
    """Trie data structure for prefix-based word suggestions."""

    def __init__(self) -> None:
        self.root = TrieNode()

    def insert(self, word: str) -> None:
        """Insert a normalized word into the Trie."""
        if not word:
            return

        current = self.root
        for char in word:
            if char not in current.children:
                current.children[char] = TrieNode()
            current = current.children[char]
        current.is_end_of_word = True

    def build(self, words: list[str]) -> None:
        """Populate the Trie from a list or vocabulary of words."""
        self.root = TrieNode()
        for word in words:
            self.insert(word)

    def _collect_words(
        self,
        node: TrieNode,
        prefix: str,
        results: list[str],
        limit: int,
    ) -> None:
        """DFS helper to gather complete words under a given Trie node."""
        if len(results) >= limit:
            return

        if node.is_end_of_word:
            results.append(prefix)
            if len(results) >= limit:
                return

        for char in sorted(node.children.keys()):
            self._collect_words(node.children[char], prefix + char, results, limit)
            if len(results) >= limit:
                return

    def suggest(self, prefix: str, limit: int = 8) -> list[str]:
        """Return up to `limit` words starting with `prefix`."""
        cleaned = prefix.strip().lower()
        if not cleaned or limit <= 0:
            return []

        current = self.root
        for char in cleaned:
            if char not in current.children:
                return []
            current = current.children[char]

        suggestions: list[str] = []
        self._collect_words(current, cleaned, suggestions, limit)
        return suggestions


if __name__ == "__main__":
    trie = AutocompleteTrie()
    trie.build(["array", "arrays", "algorithm", "algorithms", "avl", "binary", "bit"])
    print("Suggestions for 'arr':", trie.suggest("arr"))
    print("Suggestions for 'bi':", trie.suggest("bi"))