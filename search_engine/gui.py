import re
import time
from pathlib import Path
import tkinter as tk
from tkinter import ttk

from autocomplete import AutocompleteTrie
from autocorrect import suggest_corrections
from inverted_index import InvertedIndex
from ranker import rank_documents
from tokenizer import tokenize

# ---------- images (put logo.png and banner.png in the same folder as this file) ----------
ASSETS_DIR = Path(__file__).resolve().parent
LOGO_PATH = ASSETS_DIR / "logo.png"
BANNER_PATH = ASSETS_DIR / "banner.png"
LOGO_HEIGHT = 72        # target logo height in pixels
HEADER_HEIGHT = 130     # height of the banner area in pixels

# ---------- design tokens ----------
FONT = "Segoe UI"
BG = "#f3f5f9"
CARD = "#ffffff"
NAVY = "#0f172a"
ACCENT = "#2563eb"
ACCENT_DARK = "#1d4ed8"
TEXT = "#1e293b"
MUTED = "#64748b"
BORDER = "#d9dfe9"
ZEBRA = "#f8fafc"
HIT = "#fde68a"

_IGNORED_KEYS = {
    "Return", "Up", "Down", "Left", "Right", "Escape", "Tab",
    "Shift_L", "Shift_R", "Control_L", "Control_R", "Alt_L", "Alt_R",
}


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

        self._dym_target_word: str | None = None
        self._last_query = ""
        self._logo_img = None
        self._banner_raw = None
        self._banner_img = None
        self._header_job = None

        self.root.title("DSA Search Engine")
        self.root.geometry("980x700")
        self.root.minsize(780, 560)
        self.root.configure(bg=BG)
        # 1. Title bar icon (logo.png)
        self._icon_img = None
        icon_path = Path(__file__).resolve().parent / "logo.png"
        if icon_path.exists():
            try:
                self._icon_img = tk.PhotoImage(file=str(icon_path))
                self.root.iconphoto(True, self._icon_img)
            except tk.TclError:
                pass

        self._setup_style()
        self._build_widgets()

        self.root.bind("<Control-l>", self._focus_search)
        self.root.bind("<Control-L>", self._focus_search)

    # ------------------------------------------------------------------
    # Styling
    # ------------------------------------------------------------------
    def _setup_style(self) -> None:
        style = ttk.Style()
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass

        style.configure("TFrame", background=BG)
        style.configure("TLabel", background=BG, foreground=TEXT, font=(FONT, 10))

        style.configure(
            "Accent.TButton",
            background=ACCENT, foreground="white", font=(FONT, 10, "bold"),
            padding=(20, 9), borderwidth=0, focusthickness=0,
        )
        style.map("Accent.TButton", background=[("active", ACCENT_DARK), ("pressed", ACCENT_DARK)])

        style.configure(
            "Ghost.TButton",
            background=CARD, foreground=MUTED, font=(FONT, 10),
            padding=(14, 9), borderwidth=1, bordercolor=BORDER, focusthickness=0,
        )
        style.map("Ghost.TButton", background=[("active", ZEBRA)], foreground=[("active", TEXT)])

        style.configure(
            "Search.TEntry",
            fieldbackground="white", foreground=TEXT, padding=(10, 8),
            bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER,
        )
        style.map("Search.TEntry", bordercolor=[("focus", ACCENT)], lightcolor=[("focus", ACCENT)])

        style.configure(
            "Results.Treeview",
            background=CARD, fieldbackground=CARD, foreground=TEXT,
            rowheight=30, borderwidth=0, font=(FONT, 10),
        )
        style.configure(
            "Results.Treeview.Heading",
            background="#eef2f8", foreground=TEXT, font=(FONT, 10, "bold"),
            relief="flat", padding=(8, 6),
        )
        style.map(
            "Results.Treeview",
            background=[("selected", ACCENT)],
            foreground=[("selected", "white")],
        )
        style.layout("Results.Treeview", [("Treeview.treearea", {"sticky": "nswe"})])

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------
    def _card(self, parent: tk.Widget) -> tk.Frame:
        return tk.Frame(parent, bg=CARD, highlightbackground=BORDER, highlightthickness=1)

    def _build_widgets(self) -> None:
        self._build_header()

        # ----- footer (packed before body so it stays at the bottom) -----
        footer = tk.Frame(self.root, bg=BG)
        footer.pack(side=tk.BOTTOM, fill=tk.X)
        self.footer_var = tk.StringVar(
            value="Enter: search   |   Down arrow: pick a suggestion   |   Ctrl+L: focus search bar"
        )
        tk.Label(
            footer, textvariable=self.footer_var, bg=BG, fg=MUTED,
            font=(FONT, 9), anchor="w",
        ).pack(fill=tk.X, padx=22, pady=(0, 8))

        body = ttk.Frame(self.root, padding=(22, 16, 22, 4))
        body.pack(fill=tk.BOTH, expand=True)

        # ----- search card -----
        search_card = self._card(body)
        search_card.pack(fill=tk.X)
        inner = tk.Frame(search_card, bg=CARD)
        inner.pack(fill=tk.X, padx=14, pady=12)

        row = tk.Frame(inner, bg=CARD)
        row.pack(fill=tk.X)

        self.query_var = tk.StringVar()
        self.search_entry = ttk.Entry(
            row, textvariable=self.query_var, style="Search.TEntry", font=(FONT, 13)
        )
        self.search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        self.search_entry.bind("<KeyRelease>", self._on_key_release)
        self.search_entry.bind("<Return>", lambda _e: self.perform_search())
        self.search_entry.bind("<Down>", self._focus_suggestions)
        self.search_entry.bind("<Escape>", lambda _e: self._hide_suggestions())
        self.search_entry.bind("<FocusOut>", lambda _e: self.root.after(150, self._hide_if_unfocused))
        self.search_entry.focus_set()

        ttk.Button(row, text="Search", style="Accent.TButton", command=self.perform_search).pack(
            side=tk.LEFT, padx=(0, 8)
        )
        ttk.Button(row, text="Clear", style="Ghost.TButton", command=self._clear_all).pack(side=tk.LEFT)

        # "Did you mean?" prompt
        self.dym_var = tk.StringVar(value="")
        self.dym_label = tk.Label(
            inner, textvariable=self.dym_var, bg=CARD, fg=ACCENT, cursor="hand2",
            font=(FONT, 10, "underline"), anchor="w",
        )
        self.dym_label.pack(fill=tk.X, pady=(8, 0))
        self.dym_label.bind("<Button-1>", self._on_dym_click)

        # autocomplete dropdown (floats over the layout, positioned under the search bar)
        self.suggest_box = tk.Listbox(
            self.root, height=5, font=(FONT, 11), bg="white", fg=TEXT,
            selectbackground=ACCENT, selectforeground="white", activestyle="none",
            highlightthickness=1, highlightbackground=BORDER, highlightcolor=ACCENT,
            relief="flat", exportselection=False,
        )
        self.suggest_box.bind("<ButtonRelease-1>", self._accept_suggestion)
        self.suggest_box.bind("<Return>", self._accept_suggestion)
        self.suggest_box.bind("<Tab>", self._accept_suggestion)
        self.suggest_box.bind("<Escape>", self._close_suggestions_to_entry)
        self.suggest_box.bind("<Up>", self._on_suggestion_up)

        # ----- results + preview, resizable split -----
        panes = ttk.PanedWindow(body, orient=tk.VERTICAL)
        panes.pack(fill=tk.BOTH, expand=True, pady=(14, 0))

        # results card
        results_card = self._card(panes)
        panes.add(results_card, weight=3)

        res_head = tk.Frame(results_card, bg=CARD)
        res_head.pack(fill=tk.X, padx=14, pady=(10, 6))
        tk.Label(res_head, text="Results", bg=CARD, fg=TEXT, font=(FONT, 11, "bold")).pack(side=tk.LEFT)
        self.status_var = tk.StringVar(value=f"Ready. {len(self.index.doc_lengths)} documents indexed.")
        tk.Label(
            res_head, textvariable=self.status_var, bg=CARD, fg=MUTED, font=(FONT, 9), anchor="e"
        ).pack(side=tk.RIGHT)

        tree_wrap = tk.Frame(results_card, bg=CARD)
        tree_wrap.pack(fill=tk.BOTH, expand=True, padx=1, pady=(0, 1))

        columns = ("rank", "doc", "score", "matched")
        self.results_tree = ttk.Treeview(
            tree_wrap, columns=columns, show="headings", style="Results.Treeview",
            selectmode="browse", height=7,
        )
        self.results_tree.heading("rank", text="#")
        self.results_tree.heading("doc", text="Document", anchor="w")
        self.results_tree.heading("score", text="Score")
        self.results_tree.heading("matched", text="Matched terms", anchor="w")
        self.results_tree.column("rank", width=50, minwidth=40, anchor="center", stretch=False)
        self.results_tree.column("doc", width=300, minwidth=160, anchor="w")
        self.results_tree.column("score", width=110, minwidth=80, anchor="center", stretch=False)
        self.results_tree.column("matched", width=300, minwidth=120, anchor="w")
        self.results_tree.tag_configure("odd", background=CARD)
        self.results_tree.tag_configure("even", background=ZEBRA)
        self.results_tree.bind("<<TreeviewSelect>>", self._on_result_select)

        res_scroll = ttk.Scrollbar(tree_wrap, orient=tk.VERTICAL, command=self.results_tree.yview)
        self.results_tree.configure(yscrollcommand=res_scroll.set)
        self.results_tree.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        res_scroll.pack(side=tk.RIGHT, fill=tk.Y)

        # preview card
        preview_card = self._card(panes)
        panes.add(preview_card, weight=2)

        prev_head = tk.Frame(preview_card, bg=CARD)
        prev_head.pack(fill=tk.X, padx=14, pady=(10, 6))
        tk.Label(prev_head, text="Document preview", bg=CARD, fg=TEXT, font=(FONT, 11, "bold")).pack(side=tk.LEFT)
        self.preview_title_var = tk.StringVar(value="Select a result to read it here")
        tk.Label(
            prev_head, textvariable=self.preview_title_var, bg=CARD, fg=MUTED, font=(FONT, 9), anchor="e"
        ).pack(side=tk.RIGHT)

        text_wrap = tk.Frame(preview_card, bg=CARD)
        text_wrap.pack(fill=tk.BOTH, expand=True, padx=1, pady=(0, 1))

        self.preview_text = tk.Text(
            text_wrap, height=8, wrap=tk.WORD, state=tk.DISABLED, font=(FONT, 10),
            bg="white", fg=TEXT, relief="flat", padx=14, pady=10, spacing2=3,
            highlightthickness=0,
        )
        self.preview_text.tag_configure("hit", background=HIT, foreground=NAVY)
        prev_scroll = ttk.Scrollbar(text_wrap, orient=tk.VERTICAL, command=self.preview_text.yview)
        self.preview_text.configure(yscrollcommand=prev_scroll.set)
        self.preview_text.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        prev_scroll.pack(side=tk.RIGHT, fill=tk.Y)

    # ------------------------------------------------------------------
    # Header: banner image + logo + title (standard tkinter PhotoImage)
    # ------------------------------------------------------------------
    def _build_header(self) -> None:
        self.header = tk.Canvas(self.root, height=HEADER_HEIGHT, bg=NAVY, highlightthickness=0)
        self.header.pack(fill=tk.X)
        self._logo_img = self._load_logo()
        self._load_banner()
        self.header.bind("<Configure>", self._schedule_header_redraw)

    def _fit_photo(self, photo: tk.PhotoImage, target_h: int) -> tk.PhotoImage:
        h = photo.height()
        if h <= 0 or target_h <= 0:
            return photo
        if h > target_h:
            factor = max(1, round(h / target_h))
            return photo.subsample(factor, factor)
        if h < target_h:
            factor = max(1, round(target_h / h))
            return photo.zoom(factor, factor)
        return photo

    def _load_logo(self) -> tk.PhotoImage | None:
        if not LOGO_PATH.exists():
            return None
        try:
            photo = tk.PhotoImage(file=str(LOGO_PATH))
            return self._fit_photo(photo, LOGO_HEIGHT)
        except tk.TclError:
            return None

    def _load_banner(self) -> None:
        if not BANNER_PATH.exists():
            return
        try:
            self._banner_raw = tk.PhotoImage(file=str(BANNER_PATH))
            self._banner_img = self._fit_photo(self._banner_raw, HEADER_HEIGHT)
        except tk.TclError:
            self._banner_raw = None
            self._banner_img = None

    def _schedule_header_redraw(self, _event: tk.Event) -> None:
        if self._header_job is not None:
            self.root.after_cancel(self._header_job)
        self._header_job = self.root.after(60, self._redraw_header)

    def _redraw_header(self) -> None:
        self._header_job = None
        width = self.header.winfo_width()
        if width <= 1:
            return

        self.header.delete("all")
        self.header.create_rectangle(0, 0, width, HEADER_HEIGHT, fill=NAVY, outline="")

        if self._banner_img is not None:
            self.header.create_image(0, 0, image=self._banner_img, anchor="nw")

        x = 22
        mid = HEADER_HEIGHT // 2
        if self._logo_img is not None:
            self.header.create_image(x, mid, image=self._logo_img, anchor="w")
            x += self._logo_img.width() + 16

        self.header.create_text(
            x, mid - 14, text="DSA Search Engine", fill="white", font=(FONT, 20, "bold"), anchor="w"
        )
        self.header.create_text(
            x, mid + 18,
            text=f"Search {len(self.index.doc_lengths)} documents with autocomplete, autocorrect, and ranked results",
            fill="#cbd5e1", font=(FONT, 10), anchor="w",
        )

    # ------------------------------------------------------------------
    # Autocomplete dropdown
    # ------------------------------------------------------------------
    def _show_suggestions(self, words: list[str]) -> None:
        self.suggest_box.delete(0, tk.END)
        for word in words:
            self.suggest_box.insert(tk.END, word)
        self.suggest_box.configure(height=min(len(words), 5))

        self.root.update_idletasks()
        x = self.search_entry.winfo_rootx() - self.root.winfo_rootx()
        y = self.search_entry.winfo_rooty() - self.root.winfo_rooty() + self.search_entry.winfo_height()
        self.suggest_box.place(x=x, y=y, width=self.search_entry.winfo_width())
        self.suggest_box.lift()

    def _hide_suggestions(self) -> None:
        self.suggest_box.place_forget()

    def _hide_if_unfocused(self) -> None:
        if self.root.focus_get() is not self.suggest_box:
            self._hide_suggestions()

    def _focus_suggestions(self, _event: tk.Event) -> str | None:
        if not self.suggest_box.winfo_ismapped():
            return None
        self.suggest_box.focus_set()
        self.suggest_box.selection_clear(0, tk.END)
        self.suggest_box.selection_set(0)
        self.suggest_box.activate(0)
        return "break"

    def _on_suggestion_up(self, _event: tk.Event) -> str | None:
        selection = self.suggest_box.curselection()
        if selection and selection[0] == 0:
            self.search_entry.focus_set()
            return "break"
        return None

    def _close_suggestions_to_entry(self, _event: tk.Event) -> str:
        self._hide_suggestions()
        self.search_entry.focus_set()
        return "break"

    def _on_key_release(self, event: tk.Event) -> None:
        if event.keysym in _IGNORED_KEYS:
            return

        full_text = self.query_var.get()
        parts = full_text.split()
        prefix = parts[-1] if parts and not full_text.endswith(" ") else ""

        if not prefix:
            self._hide_suggestions()
            return

        words = self.trie.suggest(prefix, limit=5)
        if words:
            self._show_suggestions(list(words))
        else:
            self._hide_suggestions()

    def _accept_suggestion(self, _event: tk.Event) -> str | None:
        selection = self.suggest_box.curselection()
        if not selection:
            return None

        chosen_word = self.suggest_box.get(selection[0])
        current_text = self.query_var.get()

        if current_text.endswith(" ") or not current_text.strip():
            new_query = (current_text.rstrip() + " " + chosen_word).strip()
        else:
            words = current_text.split()
            words[-1] = chosen_word
            new_query = " ".join(words)

        self.query_var.set(new_query + " ")
        self._hide_suggestions()
        self.search_entry.focus_set()
        self.search_entry.icursor(tk.END)
        return "break"

    # ------------------------------------------------------------------
    # Search
    # ------------------------------------------------------------------
    def _update_did_you_mean(self, raw_query: str) -> None:
        self._dym_target_word = None
        self.dym_var.set("")

        tokens = tokenize(raw_query)
        if not tokens:
            return

        for token in tokens:
            if not self.index.get_postings(token):
                corrections = suggest_corrections(token, self.vocabulary, max_distance=2, limit=1)
                if corrections:
                    best_word, _dist = corrections[0]
                    self._dym_target_word = best_word
                    self.dym_var.set(f"Did you mean: {best_word}?")
                    return

    def _clear_results(self) -> None:
        self.results_tree.delete(*self.results_tree.get_children())

    def perform_search(self) -> None:
        raw_query = self.query_var.get().strip()
        self._hide_suggestions()
        self._clear_results()
        self._set_preview_text("")
        self.preview_title_var.set("Select a result to read it here")

        if not raw_query:
            self.status_var.set("Please enter a search query.")
            self.dym_var.set("")
            return

        self._last_query = raw_query
        start = time.perf_counter()
        results = rank_documents(raw_query, self.index, top_k=15)
        elapsed_ms = (time.perf_counter() - start) * 1000
        self._update_did_you_mean(raw_query)

        if not results:
            self.status_var.set(f"No matching documents for '{raw_query}'.")
            return

        self.status_var.set(f"{len(results)} result(s) for '{raw_query}' in {elapsed_ms:.1f} ms")
        for rank, (doc_id, score, matched) in enumerate(results, start=1):
            score_text = f"{score:.4f}" if isinstance(score, float) else str(score)
            if isinstance(matched, (list, tuple, set)):
                matched_text = ", ".join(str(m) for m in matched)
            else:
                matched_text = str(matched)
            tag = "even" if rank % 2 == 0 else "odd"
            self.results_tree.insert(
                "", tk.END, iid=doc_id, values=(rank, doc_id, score_text, matched_text), tags=(tag,)
            )

    def _on_dym_click(self, _event: tk.Event) -> None:
        if not self._dym_target_word:
            return

        current_text = self.query_var.get().strip()
        tokens = current_text.split()
        if len(tokens) <= 1:
            self.query_var.set(self._dym_target_word)
        else:
            cleaned_tokens = tokenize(current_text)
            for idx, tok in enumerate(cleaned_tokens):
                if not self.index.get_postings(tok) and idx < len(tokens):
                    tokens[idx] = self._dym_target_word
                    break
            self.query_var.set(" ".join(tokens))

        self.perform_search()

    # ------------------------------------------------------------------
    # Preview and helpers
    # ------------------------------------------------------------------
    def _on_result_select(self, _event: tk.Event) -> None:
        selection = self.results_tree.selection()
        if not selection:
            return

        doc_id = selection[0]
        file_path = self.docs_dir / doc_id
        if file_path.exists():
            content = file_path.read_text(encoding="utf-8", errors="replace")
            self.preview_title_var.set(doc_id)
            self._set_preview_text(content, tokenize(self._last_query))

    def _set_preview_text(self, content: str, highlight_terms=()) -> None:
        self.preview_text.config(state=tk.NORMAL)
        self.preview_text.delete("1.0", tk.END)
        self.preview_text.insert(tk.END, content)

        terms = sorted({t for t in highlight_terms if t}, key=len, reverse=True)
        if terms and content:
            pattern = re.compile(r"\b(" + "|".join(re.escape(t) for t in terms) + r")\b", re.IGNORECASE)
            for match in pattern.finditer(content):
                self.preview_text.tag_add("hit", f"1.0+{match.start()}c", f"1.0+{match.end()}c")

        self.preview_text.config(state=tk.DISABLED)

    def _clear_all(self) -> None:
        self.query_var.set("")
        self._last_query = ""
        self._dym_target_word = None
        self.dym_var.set("")
        self._hide_suggestions()
        self._clear_results()
        self._set_preview_text("")
        self.preview_title_var.set("Select a result to read it here")
        self.status_var.set(f"Ready. {len(self.index.doc_lengths)} documents indexed.")
        self.search_entry.focus_set()

    def _focus_search(self, _event: tk.Event | None = None) -> str:
        self.search_entry.focus_set()
        self.search_entry.select_range(0, tk.END)
        return "break"