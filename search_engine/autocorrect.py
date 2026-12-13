def levenshtein_distance(source: str, target: str) -> int:
    """Compute the edit distance between two strings using dynamic programming."""
    m, n = len(source), len(target)
    if m == 0:
        return n
    if n == 0:
        return m

    dp = [[0] * (n + 1) for _ in range(m + 1)]

    for i in range(m + 1):
        dp[i][0] = i
    for j in range(n + 1):
        dp[0][j] = j

    for i in range(1, m + 1):
        for j in range(1, n + 1):
            cost = 0 if source[i - 1] == target[j - 1] else 1
            dp[i][j] = min(
                dp[i - 1][j] + 1,      # deletion
                dp[i][j - 1] + 1,      # insertion
                dp[i - 1][j - 1] + cost,  # substitution
            )

    return dp[m][n]


def suggest_corrections(
    word: str,
    vocabulary: list[str],
    max_distance: int = 2,
    limit: int = 5,
) -> list[tuple[str, int]]:
    """Return close vocabulary matches as (candidate_word, edit_distance)."""
    cleaned = word.strip().lower()
    if not cleaned or not vocabulary or limit <= 0:
        return []

    candidates: list[tuple[str, int]] = []
    for candidate in vocabulary:
        # Skip words whose length difference already exceeds max_distance
        if abs(len(candidate) - len(cleaned)) > max_distance:
            continue
        dist = levenshtein_distance(cleaned, candidate)
        if 0 < dist <= max_distance:
            candidates.append((candidate, dist))

    candidates.sort(key=lambda item: (item[1], abs(len(item[0]) - len(cleaned)), item[0]))
    return candidates[:limit]


if __name__ == "__main__":
    vocab = ["search", "binary", "tree", "hash", "table", "graph", "queue", "stack"]
    print("Corrections for 'serch':", suggest_corrections("serch", vocab))
    print("Corrections for 'binaery':", suggest_corrections("binaery", vocab))