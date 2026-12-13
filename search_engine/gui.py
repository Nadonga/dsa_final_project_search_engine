from pathlib import Path
import tkinter as tk
from tkinter import ttk

from autocomplete import AutocompleteTrie
from autocorrect import suggest_corrections
from inverted_index import InvertedIndex
from ranker import rank_documents
from tokenizer import tokenize


class SearchEngineGUI:
    """Tkinter graphical interface for the document search engine."""

    def __init__(
        self,
        root: tk.Tk,
        docs_dir: Path,
        index: InvertedIndex,
        trie: AutocompleteTrie,
        vocabulary: list[str],
    ) -> None:
        self.root = root
        self.docs_dir = docs_dir
        self.index = index
        self.trie = trie
        self.vocabulary = vocabulary

        self.root.title("DSA Search Engine")
        self.root.geometry("820x600")

        self._build_widgets()

    def _build_widgets(self) -> None:
        main_frame = ttk.Frame(self.root, padding=12)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Search bar row
        search_row = ttk.Frame(main_frame)
        search_row.pack(fill=tk.X)

        self.query_var = tk.StringVar()
        self.search_entry = ttk.Entry(search_row, textvariable=self.query_var, font=("Segoe UI", 11))
        self.search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 8))
        self.search_entry.bind("<KeyRelease>", self._on_key_release)
        self.search_entry.bind("<Return>", lambda _event: self.perform_search())
        self.search_entry.focus_set()

        search_btn = ttk.Button(search_row, text="Search", command=self.perform_search)
        search_btn.pack(side=tk.RIGHT)

        # Autocomplete suggestions row
        ac_frame = ttk.Frame(main_frame)
        ac_frame.pack(fill=tk.X, pady=(6, 2))
        ttk.Label(ac_frame, text="Autocomplete:").pack(side=tk.LEFT, padx=(0, 6))

        self.suggestions_listbox = tk.Listbox(ac_frame, height=3, exportselection=False)
        self.suggestions_listbox.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.suggestions_listbox.bind("<<ListboxSelect>>", self._on_suggestion_select)

        # "Did you mean?" prompt label
        self.dym_var = tk.StringVar(value="")
        self.dym_label = tk.Label(
            main_frame,
            textvariable=self.dym_var,
            fg="#1d4ed8",
            cursor="hand2",
            font=("Segoe UI", 10, "underline"),
            anchor="w",
        )
        self.dym_label.pack(fill=tk.X, pady=(6, 4))
        self.dym_label.bind("<Button-1>", self._on_dym_click)
        self._dym_target_word: str | None = None

        # Status / summary label
        self.status_var = tk.StringVar(value=f"Ready — {len(self.index.doc_lengths)} documents indexed.")
        ttk.Label(main_frame, textvariable=self.status_var).pack(fill=tk.X, pady=(0, 4))

        # Ranked results list
        ttk.Label(main_frame, text="Ranked Results (click a document to preview):").pack(anchor="w")
        results_frame = ttk.Frame(main_frame)
        results_frame.pack(fill=tk.BOTH, expand=True, pady=(2, 8))

        self.results_listbox = tk.Listbox(results_frame, height=8, exportselection=False)
        self.results_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        self.results_listbox.bind("<<ListboxSelect>>", self._on_result_select)

        results_scroll = ttk.Scrollbar(results_frame, orient=tk.VERTICAL, command=self.results_listbox.yview)
        results_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.results_listbox.config(yscrollcommand=results_scroll.set)

        self._current_doc_ids: list[str] = []

        # Document content preview
        ttk.Label(main_frame, text="Document Preview:").pack(anchor="w")
        preview_frame = ttk.Frame(main_frame)
        preview_frame.pack(fill=tk.BOTH, expand=True, pady=(2, 0))

        self.preview_text = tk.Text(preview_frame, height=8, wrap=tk.WORD, state=tk.DISABLED)
        self.preview_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        preview_scroll = ttk.Scrollbar(preview_frame, orient=tk.VERTICAL, command=self.preview_text.yview)
        preview_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        self.preview_text.config(yscrollcommand=preview_scroll.set)

    def _on_key_release(self, event: tk.Event) -> None:
        if event.keysym in ("Return", "Up", "Down", "Left", "Right", "Escape"):
            return

        full_text = self.query_var.get()
        # Use the last typed word as prefix for autocomplete
        parts = full_text.split()
        prefix = parts[-1] if parts and not full_text.endswith(" ") else ""

        self.suggestions_listbox.delete(0, tk.END)
        if not prefix:
            return

        for word in self.trie.suggest(prefix, limit=5):
            self.suggestions_listbox.insert(tk.END, word)

    def _on_suggestion_select(self, _event: tk.Event) -> None:
        selection = self.suggestions_listbox.curselection()
        if not selection:
            return

        chosen_word = self.suggestions_listbox.get(selection[0])
        current_text = self.query_var.get()

        if current_text.endswith(" ") or not current_text.strip():
            new_query = (current_text.rstrip() + " " + chosen_word).strip()
        else:
            words = current_text.split()
            words[-1] = chosen_word
            new_query = " ".join(words)

        self.query_var.set(new_query + " ")
        self.suggestions_listbox.delete(0, tk.END)
        self.search_entry.icursor(tk.END)
        self.search_entry.focus_set()

    def _update_did_you_mean(self, raw_query: str) -> None:
        self._dym_target_word = None
        self.dym_var.set("")

        tokens = tokenize(raw_query)
        if not tokens:
            return

        # Check tokens not found directly in index
        for token in tokens:
            if not self.index.get_postings(token):
                corrections = suggest_corrections(token, self.vocabulary, max_distance=2, limit=1)
                if corrections:
                    best_word, _dist = corrections[0]
                    self._dym_target_word = best_word
                    self.dym_var.set(f"Did you mean: {best_word}?")
                    return

    def perform_search(self) -> None:
        raw_query = self.query_var.get().strip()
        self.suggestions_listbox.delete(0, tk.END)
        self.results_listbox.delete(0, tk.END)
        self._current_doc_ids.clear()
        self._set_preview_text("")

        if not raw_query:
            self.status_var.set("Please enter a search query.")
            self.dym_var.set("")
            return

        results = rank_documents(raw_query, self.index, top_k=15)
        self._update_did_you_mean(raw_query)

        if not results:
            self.status_var.set(f"No matching documents found for '{raw_query}'.")
            return

        self.status_var.set(f"Found {len(results)} result(s) for '{raw_query}'.")
        for rank, (doc_id, score, matched) in enumerate(results, start=1):
            self._current_doc_ids.append(doc_id)
            line = f"{rank}. {doc_id}  —  Score: {score}  (Matched terms: {matched})"
            self.results_listbox.insert(tk.END, line)

    def _on_dym_click(self, _event: tk.Event) -> None:
        if not self._dym_target_word:
            return

        current_text = self.query_var.get().strip()
        tokens = current_text.split()
        if len(tokens) <= 1:
            self.query_var.set(self._dym_target_word)
        else:
            # Replace the first unknown token with the suggested word
            cleaned_tokens = tokenize(current_text)
            for idx, tok in enumerate(cleaned_tokens):
                if not self.index.get_postings(tok) and idx < len(tokens):
                    tokens[idx] = self._dym_target_word
                    break
            self.query_var.set(" ".join(tokens))

        self.perform_search()

    def _on_result_select(self, _event: tk.Event) -> None:
        selection = self.results_listbox.curselection()
        if not selection:
            return

        doc_id = self._current_doc_ids[selection[0]]
        file_path = self.docs_dir / doc_id
        if file_path.exists():
            content = file_path.read_text(encoding="utf-8")
            self._set_preview_text(content)

    def _set_preview_text(self, content: str) -> None:
        self.preview_text.config(state=tk.NORMAL)
        self.preview_text.delete("1.0", tk.END)
        self.preview_text.insert(tk.END, content)
        self.preview_text.config(state=tk.DISABLED)