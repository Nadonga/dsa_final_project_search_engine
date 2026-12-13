import re


def tokenize(text: str) -> list[str]:
    """Normalize text to lowercase alphanumeric words."""
    return re.findall(r"[a-z0-9]+", text.lower())


if __name__ == "__main__":
    sample = "Hello, World! Arrays & Linked-Lists in 2026."
    print("Tokens:", tokenize(sample))