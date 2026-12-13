from pathlib import Path
from tokenizer import tokenize


def load_documents(docs_dir: Path) -> dict[str, list[str]]:
    """Load all .txt files from docs_dir and return {filename: tokens}."""
    documents: dict[str, list[str]] = {}

    if not docs_dir.exists():
        raise FileNotFoundError(f"Folder not found: {docs_dir}")

    for file_path in sorted(docs_dir.glob("*.txt")):
        text = file_path.read_text(encoding="utf-8")
        documents[file_path.name] = tokenize(text)

    return documents


if __name__ == "__main__":
    base_dir = Path(__file__).resolve().parent
    docs_path = base_dir / "dataset" / "docs"

    docs = load_documents(docs_path)
    print(f"Loaded {len(docs)} documents.")

    for filename, tokens in list(docs.items())[:3]:
        print(f"- {filename}: {len(tokens)} tokens | sample: {tokens[:8]}")