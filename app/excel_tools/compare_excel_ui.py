import os, tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk
from .compare_excel import compare_excel_files
import threading
from app.common.theme import COLORS, FONTS
from app.common.ui import build_tool_heading

class CompareExcelFrame(ctk.CTkFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self.file_a = tk.StringVar()
        self.file_b = tk.StringVar()
        self.output = tk.StringVar()
        self.key = tk.StringVar()
        self._build_ui()

    def _build_ui(self):
        build_tool_heading(self, "Dataset Workflows", "Reconcile Datasets", "Review matching and unmatched records across two datasets.")

        for label, var, browse_cmd in [
            ("First file (reference):", self.file_a, self._browse_a),
            ("Second file (comparison):", self.file_b, self._browse_b)
        ]:
            ctk.CTkLabel(self, text=label, font=FONTS["body"]).pack(anchor="w", padx=20)
            row = ctk.CTkFrame(self, fg_color="transparent")
            row.pack(fill="x", padx=20, pady=5)
            ctk.CTkEntry(row, textvariable=var, height=30).pack(side="left", fill="x", expand=True, padx=(0,10))
            ctk.CTkButton(row, text="Browse", font=FONTS["btn"],
                          fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
                          command=browse_cmd).pack(side="right")

        ctk.CTkLabel(self, text="Column to match:", font=FONTS["body"]).pack(anchor="w", padx=20)
        ctk.CTkEntry(self, textvariable=self.key, height=30).pack(fill="x", padx=20, pady=5)

        ctk.CTkLabel(self, text="Output folder:", font=FONTS["body"]).pack(anchor="w", padx=20)
        out_row = ctk.CTkFrame(self, fg_color="transparent")
        out_row.pack(fill="x", padx=20, pady=5)
        ctk.CTkEntry(out_row, textvariable=self.output, height=30).pack(side="left", fill="x", expand=True, padx=(0,10))
        ctk.CTkButton(out_row, text="Browse", font=FONTS["btn"],
                      fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
                      command=lambda: self.output.set(filedialog.askdirectory() or self.output.get())).pack(side="right")

        self.progress = ctk.CTkProgressBar(self, mode="indeterminate", height=10)
        self.progress.pack_forget()

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=20, pady=15)
        ctk.CTkButton(btn_row, text="⚡ Compare Files", font=FONTS["btn"],
                      fg_color=COLORS["success"], hover_color="#059669",
                      command=self._start).pack(side="left", padx=(0,10))
        ctk.CTkButton(btn_row, text="🗑️ Clear All", font=FONTS["btn"],
                      fg_color=COLORS["accent_light"], text_color=COLORS["text_light"],
                      hover_color="#CBD5E1", command=self._clear).pack(side="left")

        self.status = ctk.CTkLabel(self, text="", font=FONTS["body"], text_color=COLORS["muted"])
        self.status.pack(pady=10)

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
        self.status.configure(text=f"✅ {msg}" if success else f"❌ {msg}",
                              text_color=COLORS["success"] if success else COLORS["danger"])
