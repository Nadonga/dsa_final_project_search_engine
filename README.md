# DSA Search Engine

A desktop document search engine built with Python and Tkinter for our DSA final project. It indexes text files from `dataset/docs/` and lets you search them with autocomplete, basic autocorrect ("Did you mean?"), ranked results, and a built-in document preview with highlighted matches.

## How it works

Each core feature is built around a specific data structure or algorithm:

- **Inverted Index (`inverted_index.py`)**: Uses nested dictionaries to map each word to the documents it appears in and how often (`{word: {doc_id: count}}`). It also keeps track of document lengths for ranking.
- **Autocomplete (`autocomplete.py`)**: Stores the indexed vocabulary in a Trie. As you type, it walks the prefix and runs a DFS to pull up to 5 alphabetical suggestions.
- **Autocorrect (`autocorrect.py`)**: Uses dynamic programming to compute Levenshtein edit distance. If a word isn't in the index, it looks for the closest match within an edit distance of 2 (skipping words whose length difference is already too big).
- **GUI (`gui.py`)**: Ties everything together in Tkinter. Includes a floating suggestion box, a results table showing rank/score/matched terms/search time, and a preview pane that highlights matching words using regex.

## Files

```text
autocomplete.py      # Trie for prefix suggestions
autocorrect.py       # Levenshtein distance spellcheck
inverted_index.py    # Inverted index and doc length tracking
gui.py               # Tkinter UI (SearchEngineGUI)
tokenizer.py         # Text tokenization (imported by gui.py)
ranker.py            # Result ranking (imported by gui.py)
dataset/docs/        # Folder with the text files to index
logo.png             # Optional window icon and header logo
banner.png           # Optional header background image
```

## Running it

You just need **Python 3.10+** and **Tkinter** (no pip installs needed—everything uses the standard library).

1. Put your text documents inside `dataset/docs/`.
2. *(Optional)* Drop a `logo.png` and `banner.png` next to `gui.py` if you want the custom header images.
3. Run your main script that loads the documents, builds the index and Trie, and starts `SearchEngineGUI`.

If you want to test the individual modules on their own, each one has a quick test block at the bottom:

```bash
python inverted_index.py
python autocomplete.py
python autocorrect.py
```

## Controls

- **Enter**: Run search (or pick the highlighted suggestion)
- **Down / Up arrows**: Move between the search bar and the autocomplete list
- **Tab**: Accept the selected suggestion
- **Esc**: Close the suggestion dropdown
- **Ctrl + L**: Jump back to the search bar and select the text
- Clicking **"Did you mean?"** swaps out the typo and re-runs the search automatically.
- Clicking a row in the results opens the file in the preview pane with your query terms highlighted.

## Group Members

Indexing & Ranking Lead - Manalo, Eugene John G.

Autocomplete - Apale, Michael Sam C.

Autocorrect Lead - Babaran, Doluel

GUI Developer - Nadonga, Yael Francis

Documentation & Testing Lead - Lucban, Angela
