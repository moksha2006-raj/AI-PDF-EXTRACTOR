
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import fitz  # PyMuPDF
import re
from collections import Counter
import os

# =========================
# APPLICATION CONFIGURATION
# =========================

APP_NAME = "AI PDF EXTRACTOR"

BG = "#0B1020"
PANEL = "#151C32"
PANEL_LIGHT = "#1D2742"
PURPLE = "#8B5CF6"
BLUE = "#60A5FA"
WHITE = "#F1F5F9"
MUTED = "#A7B3CC"
GREEN = "#34D399"

STOP_WORDS = set("""
a an the and or but if then than so because as at by for from
in into of on onto to up with without is am are was were be been
being do does did have has had can could will would should may might
must this that these those it its i me my we our you your he she they
them their what which who whom when where why how not no yes also
very more most some any all each other such only own same too just
about after before between through during above below over under
again further once here there
""".split())


class AIPDFExtractor:
    def __init__(self, root):
        self.root = root
        self.root.title("AI PDF EXTRACTOR | Intelligent Document Reader")
        self.root.geometry("1180x760")
        self.root.minsize(850, 600)
        self.root.configure(bg=BG)

        self.pdf_path = None
        self.pages = []
        self.current_page = 0
        self.search_matches = []
        self.search_index = -1

        self.setup_styles()
        self.build_interface()

    # =========================
    # UI STYLING
    # =========================

    def setup_styles(self):
        style = ttk.Style()
        style.theme_use("clam")

        style.configure(
            "TCombobox",
            fieldbackground=PANEL_LIGHT,
            background=PANEL_LIGHT,
            foreground=WHITE
        )

        style.configure(
            "Vertical.TScrollbar",
            background=PANEL_LIGHT,
            troughcolor=BG,
            bordercolor=BG,
            arrowcolor=WHITE
        )

    def make_button(self, parent, text, command,
                    color=PURPLE, width=None):
        button = tk.Button(
            parent,
            text=text,
            command=command,
            bg=color,
            fg=WHITE,
            activebackground=BLUE,
            activeforeground=WHITE,
            relief="flat",
            bd=0,
            padx=12,
            pady=9,
            cursor="hand2",
            font=("Segoe UI", 10, "bold")
        )
        if width:
            button.configure(width=width)
        return button

    def build_interface(self):
        # Header
        header = tk.Frame(self.root, bg=BG)
        header.pack(fill="x", padx=22, pady=(18, 12))

        title = tk.Label(
            header,
            text="✦ AI PDF EXTRACTOR",
            font=("Segoe UI", 23, "bold"),
            fg=WHITE,
            bg=BG
        )
        title.pack(side="left")

        tk.Label(
            header,
            text="INTELLIGENT DOCUMENT READER",
            font=("Segoe UI", 9, "bold"),
            fg=BLUE,
            bg=BG
        ).pack(side="right", pady=12)

        # Toolbar
        toolbar = tk.Frame(self.root, bg=PANEL)
        toolbar.pack(fill="x", padx=22, pady=(0, 12))

        self.make_button(
            toolbar, "📂 Open PDF", self.open_pdf
        ).pack(side="left", padx=8, pady=10)

        self.make_button(
            toolbar, "📋 Copy Page", self.copy_page, BLUE
        ).pack(side="left", padx=4)

        self.make_button(
            toolbar, "💾 Save Text", self.save_text, GREEN
        ).pack(side="left", padx=4)

        self.make_button(
            toolbar, "📝 Summarize", self.summarize, "#6D5AE6"
        ).pack(side="left", padx=4)

        self.make_button(
            toolbar, "🔑 Keywords", self.show_keywords, "#475569"
        ).pack(side="left", padx=4)

        # Document information
        self.file_label = tk.Label(
            self.root,
            text="No PDF selected — click Open PDF to begin",
            bg=BG,
            fg=MUTED,
            font=("Segoe UI", 10),
            anchor="w"
        )
        self.file_label.pack(fill="x", padx=24, pady=(0, 10))

        # Main content
        content = tk.Frame(self.root, bg=BG)
        content.pack(fill="both", expand=True, padx=22, pady=(0, 12))

        content.columnconfigure(0, weight=3)
        content.columnconfigure(1, weight=2)
        content.rowconfigure(1, weight=1)

        # Page navigation
        navigation = tk.Frame(content, bg=PANEL)
        navigation.grid(
            row=0, column=0, columnspan=2,
            sticky="ew", pady=(0, 10)
        )

        self.make_button(
            navigation, "◀ Previous", self.previous_page, "#374151"
        ).pack(side="left", padx=8, pady=8)

        self.page_label = tk.Label(
            navigation,
            text="Page 0 / 0",
            bg=PANEL,
            fg=WHITE,
            font=("Segoe UI", 10, "bold")
        )
        self.page_label.pack(side="left", padx=12)

        self.make_button(
            navigation, "Next ▶", self.next_page, "#374151"
        ).pack(side="left", padx=4)

        # Search
        tk.Label(
            navigation,
            text="Search current page:",
            bg=PANEL,
            fg=MUTED,
            font=("Segoe UI", 9)
        ).pack(side="left", padx=(22, 5))

        self.search_entry = tk.Entry(
            navigation,
            bg=PANEL_LIGHT,
            fg=WHITE,
            insertbackground=WHITE,
            relief="flat",
            font=("Segoe UI", 10),
            width=20
        )
        self.search_entry.pack(side="left", ipady=7, padx=4)
        self.search_entry.bind("<Return>", lambda event: self.search_text())

        self.make_button(
            navigation, "Find", self.search_text, PURPLE
        ).pack(side="left", padx=4)

        # PDF text panel
        left = tk.Frame(content, bg=PANEL)
        left.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        left.rowconfigure(1, weight=1)
        left.columnconfigure(0, weight=1)

        tk.Label(
            left,
            text="  EXTRACTED DOCUMENT TEXT",
            bg=PANEL,
            fg=WHITE,
            font=("Segoe UI", 11, "bold"),
            anchor="w"
        ).grid(row=0, column=0, sticky="ew", padx=8, pady=10)

        self.text_area = tk.Text(
            left,
            wrap="word",
            bg="#0F172A",
            fg="#E2E8F0",
            insertbackground=WHITE,
            selectbackground=PURPLE,
            font=("Consolas", 10),
            relief="flat",
            padx=14,
            pady=14,
            undo=False
        )
        self.text_area.grid(
            row=1, column=0, sticky="nsew",
            padx=(10, 0), pady=(0, 10)
        )

        text_scroll = ttk.Scrollbar(
            left, orient="vertical",
            command=self.text_area.yview
        )
        text_scroll.grid(row=1, column=1, sticky="ns", pady=(0, 10))
        self.text_area.configure(yscrollcommand=text_scroll.set)

        self.text_area.tag_configure(
            "search_match",
            background="#FBBF24",
            foreground="#111827"
        )

        # Insights panel
        right = tk.Frame(content, bg=PANEL)
        right.grid(row=1, column=1, sticky="nsew", padx=(8, 0))
        right.rowconfigure(1, weight=1)
        right.rowconfigure(3, weight=1)
        right.columnconfigure(0, weight=1)

        tk.Label(
            right,
            text="  DOCUMENT INSIGHTS",
            bg=PANEL,
            fg=WHITE,
            font=("Segoe UI", 11, "bold"),
            anchor="w"
        ).grid(row=0, column=0, sticky="ew", padx=8, pady=10)

        self.summary_box = tk.Text(
            right,
            wrap="word",
            bg="#0F172A",
            fg=WHITE,
            insertbackground=WHITE,
            font=("Segoe UI", 10),
            relief="flat",
            padx=12,
            pady=12
        )
        self.summary_box.grid(
            row=1, column=0, sticky="nsew", padx=10
        )
        self.summary_box.insert(
            "1.0",
            "Your document summary will appear here.\n\n"
            "Click Summarize after opening a PDF."
        )
        self.summary_box.configure(state="disabled")

        tk.Label(
            right,
            text="  IMPORTANT KEYWORDS",
            bg=PANEL,
            fg=WHITE,
            font=("Segoe UI", 11, "bold"),
            anchor="w"
        ).grid(row=2, column=0, sticky="ew", padx=8, pady=10)

        self.keywords_box = tk.Text(
            right,
            wrap="word",
            bg="#0F172A",
            fg=GREEN,
            font=("Segoe UI", 10),
            relief="flat",
            padx=12,
            pady=12
        )
        self.keywords_box.grid(
            row=3, column=0, sticky="nsew", padx=10
        )
        self.keywords_box.insert(
            "1.0",
            "Extracted keywords will appear here."
        )
        self.keywords_box.configure(state="disabled")

        # Status bar
        self.status = tk.Label(
            self.root,
            text="Ready | Open a PDF to start",
            bg=PANEL,
            fg=MUTED,
            font=("Segoe UI", 9),
            anchor="w",
            padx=20,
            pady=9
        )
        self.status.pack(fill="x", side="bottom")

    # =========================
    # PDF PROCESSING
    # =========================

    def open_pdf(self):
        path = filedialog.askopenfilename(
            title="Select a PDF document",
            filetypes=[("PDF files", "*.pdf")]
        )

        if not path:
            return

        try:
            with fitz.open(path) as document:
                if document.is_encrypted:
                    raise ValueError(
                        "This PDF is password-protected. "
                        "Please open an accessible PDF."
                    )

                if len(document) == 0:
                    raise ValueError("The PDF contains no pages.")

                extracted_pages = [
                    page.get_text("text")
                    for page in document
                ]

            self.pdf_path = path
            self.pages = extracted_pages
            self.current_page = 0
            self.search_matches = []
            self.search_index = -1

            self.file_label.configure(
                text=f"📄 {os.path.basename(path)}"
            )

            self.display_page()
            self.set_box(
                self.summary_box,
                "PDF loaded successfully.\n\n"
                "Click Summarize to generate a basic "
                "extractive summary of the document."
            )
            self.set_box(
                self.keywords_box,
                "Click Keywords to identify frequent "
                "meaningful words in the document."
            )

            total_chars = sum(len(p) for p in self.pages)
            self.status.configure(
                text=f"Loaded {len(self.pages)} pages | "
                     f"{total_chars:,} characters extracted"
            )

            if total_chars == 0:
                messagebox.showinfo(
                    "No selectable text",
                    "No selectable text was found. "
                    "This may be a scanned PDF. OCR support "
                    "can be added in a later version."
                )

        except Exception as error:
            messagebox.showerror(
                "PDF Error",
                f"Could not open this PDF.\n\nDetails: {error}"
            )

    def display_page(self):
        if not self.pages:
            return

        self.text_area.configure(state="normal")
        self.text_area.delete("1.0", "end")
        self.text_area.insert("1.0", self.pages[self.current_page])
        self.text_area.tag_remove("search_match", "1.0", "end")
        self.text_area.configure(state="normal")

        self.page_label.configure(
            text=f"Page {self.current_page + 1} / {len(self.pages)}"
        )

    def previous_page(self):
        if not self.pages:
            messagebox.showinfo("No PDF", "Please open a PDF first.")
            return

        if self.current_page > 0:
            self.current_page -= 1
            self.display_page()
            self.status.configure(text="Previous page opened.")
        else:
            self.status.configure(text="You are already on the first page.")

    def next_page(self):
        if not self.pages:
            messagebox.showinfo("No PDF", "Please open a PDF first.")
            return

        if self.current_page < len(self.pages) - 1:
            self.current_page += 1
            self.display_page()
            self.status.configure(text="Next page opened.")
        else:
            self.status.configure(text="You are already on the last page.")

    # =========================
    # SEARCH
    # =========================

    def search_text(self):
        if not self.pages:
            messagebox.showinfo("No PDF", "Please open a PDF first.")
            return

        query = self.search_entry.get().strip()

        if not query:
            messagebox.showinfo(
                "Search",
                "Please enter a word or phrase to search."
            )
            return

        self.text_area.tag_remove("search_match", "1.0", "end")

        content = self.pages[self.current_page]
        matches = list(
            re.finditer(re.escape(query), content, re.IGNORECASE)
        )

        if not matches:
            self.status.configure(
                text=f"No match for '{query}' on this page."
            )
            messagebox.showinfo(
                "No results",
                f"'{query}' was not found on the current page."
            )
            return

        self.search_matches = matches
        self.search_index = (
            (self.search_index + 1) % len(matches)
            if getattr(self, "_last_query", None) == query
            and getattr(self, "_last_page", None) == self.current_page
            else 0
        )

        self._last_query = query
        self._last_page = self.current_page

        match = matches[self.search_index]
        start = f"1.0 + {match.start()} chars"
        end = f"1.0 + {match.end()} chars"

        self.text_area.tag_add("search_match", start, end)
        self.text_area.see(start)

        self.status.configure(
            text=f"Match {self.search_index + 1} of {len(matches)} "
                 f"on this page."
        )

    # =========================
    # COPY AND SAVE
    # =========================ru

    def copy_page(self):
        if not self.pages:
            messagebox.showinfo("No PDF", "Please open a PDF first.")
            return

        text = self.pages[self.current_page]

        if not text.strip():
            messagebox.showinfo(
                "Empty page",
                "This page contains no selectable text."
            )
            return

        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.root.update()
        self.status.configure(text="Current page text copied.")

    def save_text(self):
        if not self.pages:
            messagebox.showinfo("No PDF", "Please open a PDF first.")
            return

        path = filedialog.asksaveasfilename(
            title="Save extracted text",
            defaultextension=".txt",
            filetypes=[("Text files", "*.txt")]
        )

        if not path:
            return

        try:
            with open(path, "w", encoding="utf-8") as file:
                for number, page_text in enumerate(self.pages, start=1):
                    file.write(f"\n{'=' * 18} PAGE {number} {'=' * 18}\n")
                    file.write(page_text)
                    file.write("\n")

            self.status.configure(text=f"Text saved to {path}")
            messagebox.showinfo(
                "Saved",
                "All extracted page text was saved successfully."
            )

        except OSError as error:
            messagebox.showerror(
                "Save Error",
                f"Could not save the file.\n\n{error}"
            )

    # =========================
    # SUMMARY
    # =========================

    def summarize(self):
        if not self.pages:
            messagebox.showinfo("No PDF", "Please open a PDF first.")
            return

        text = "\n".join(self.pages)
        summary = self.make_summary(text)

        self.set_box(self.summary_box, summary)
        self.status.configure(
            text="Basic text-based summary generated."
        )

    def make_summary(self, text):
        sentences = re.split(r'(?<=[.!?])\s+', text.strip())
        sentences = [
            sentence.strip()
            for sentence in sentences
            if len(sentence.split()) >= 5
        ]

        if not sentences:
            return (
                "There is not enough readable text to create a summary.\n\n"
                "If this is a scanned PDF, OCR may be needed."
            )

        if len(sentences) <= 5:
            return "BASIC SUMMARY\n\n" + "\n\n".join(sentences)

        words = re.findall(r"\b[a-zA-Z]{3,}\b", text.lower())
        frequencies = Counter(
            word for word in words if word not in STOP_WORDS
        )

        if not frequencies:
            return "Not enough meaningful words to summarize."

        scored = []

        for index, sentence in enumerate(sentences):
            sentence_words = re.findall(
                r"\b[a-zA-Z]{3,}\b", sentence.lower()
            )
            score = sum(
                frequencies[word] for word in sentence_words
            ) / max(len(sentence_words), 1)

            scored.append((score, index, sentence))

        top_sentences = sorted(
            scored, key=lambda item: item[0], reverse=True
        )[:5]

        # Preserve the original sentence order.
        top_sentences.sort(key=lambda item: item[1])

        result = "\n\n".join(item[2] for item in top_sentences)

        return (
            "BASIC EXTRACTIVE SUMMARY\n\n"
            + result
            + "\n\nNote: This is a simple, extractive summary. "
              "It selects sentences from your PDF; it is not an "
              "AI-generated interpretation."
        )

    # =========================
    # KEYWORD EXTRACTION
    # =========================

    def show_keywords(self):
        if not self.pages:
            messagebox.showinfo("No PDF", "Please open a PDF first.")
            return

        text = "\n".join(self.pages).lower()
        words = re.findall(r"\b[a-zA-Z]{3,}\b", text)

        filtered = [
            word for word in words
            if word not in STOP_WORDS
        ]

        frequencies = Counter(filtered)
        common = frequencies.most_common(20)

        if not common:
            result = "No meaningful keywords found."
        else:
            result = "TOP KEYWORDS\n\n"
            result += "\n".join(
                f"{index}. {word} — {count} occurrences"
                for index, (word, count) in enumerate(common, start=1)
            )
            result += (
                "\n\nNote: These are frequent words, not "
                "AI-understood concepts."
            )

        self.set_box(self.keywords_box, result)
        self.status.configure(text="Keyword extraction completed.")

    # =========================
    # HELPER
    # =========================

    def set_box(self, widget, text):
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", text)
        widget.configure(state="disabled")


# =========================
# START APPLICATION
# =========================

if __name__ == "__main__":
    root = tk.Tk()
    app = AIPDFExtractor(root)
    root.mainloop()
