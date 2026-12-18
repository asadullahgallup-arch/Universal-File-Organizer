import os, tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk
from .compare_excel import compare_excel_files
import threading
from app.common.theme import COLORS, FONTS
from app.common.ui import build_tool_heading, form_card, path_field, secondary_button

class CompareExcelFrame(ctk.CTkFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self.file_a = tk.StringVar()
        self.file_b = tk.StringVar()
        self.output = tk.StringVar()
        self.key = tk.StringVar()
        self._build_ui()

    def _build_ui(self):
        content = ctk.CTkScrollableFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True)
        build_tool_heading(content, "Dataset Workflows", "Reconcile Datasets",
                           "Review matching and unmatched records across two datasets.")
        sources = form_card(content, "Source datasets", "Choose the reference file and the file to compare.")
        path_field(sources, "Reference file", self.file_a, self._browse_a)
        path_field(sources, "Comparison file", self.file_b, self._browse_b)
        options = form_card(content, "Matching and output", "Use the column name shared by both files.")
        ctk.CTkLabel(options, text="Column to match", font=FONTS["small"],
                     text_color=COLORS["muted"]).pack(anchor="w", padx=18, pady=(4, 2))
        ctk.CTkEntry(options, textvariable=self.key, height=34, corner_radius=7).pack(
            fill="x", padx=18, pady=(0, 8))
        path_field(options, "Output folder", self.output,
                   lambda: self.output.set(filedialog.askdirectory() or self.output.get()))
        actions = ctk.CTkFrame(content, fg_color="transparent")
        actions.pack(fill="x", padx=18, pady=(12, 4))
        ctk.CTkButton(actions, text="Compare files", font=FONTS["btn"], height=36,
                      fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
                      command=self._start).pack(side="left", padx=(0, 8))
        secondary_button(actions, "Clear all", self._clear).pack(side="left")
        self.progress = ctk.CTkProgressBar(content, mode="indeterminate", height=8)
        self.status = ctk.CTkLabel(content, text="", font=FONTS["small"],
                                   text_color=COLORS["muted"], wraplength=650, justify="left")
        self.status.pack(anchor="w", padx=18, pady=8)

    def _browse_a(self): self.file_a.set(filedialog.askopenfilename(filetypes=[("Excel/CSV files", "*.xlsx *.xls *.csv")]) or self.file_a.get())
    def _browse_b(self): self.file_b.set(filedialog.askopenfilename(filetypes=[("Excel/CSV files", "*.xlsx *.xls *.csv")]) or self.file_b.get())

    def _clear(self):
        self.file_a.set(""); self.file_b.set(""); self.key.set(""); self.output.set("")
        self.status.configure(text=""); self.progress.pack_forget()

    def _start(self):
        if not self.file_a.get() or not self.file_b.get() or not self.key.get().strip() or not self.output.get():
            messagebox.showwarning("Missing", "All fields required.")
            return
        self.progress.pack(fill="x", padx=20, pady=5)
        self.progress.start()
        self.status.configure(text="Comparing...", text_color=COLORS["muted"])
        threading.Thread(target=self._run, args=(self.file_a.get(), self.file_b.get(), self.key.get().strip(), self.output.get()), daemon=True).start()

    def _run(self, a, b, key, out):
        success, msg = compare_excel_files(a, b, key, out)
        self.after(0, lambda: self._done(success, msg))

    def _done(self, success, msg):
        self.progress.stop()
        self.progress.pack_forget()
        self.status.configure(text=f"Completed · {msg}" if success else f"Failed · {msg}",
                              text_color=COLORS["success"] if success else COLORS["danger"])
