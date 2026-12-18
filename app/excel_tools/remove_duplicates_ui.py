import os, tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk
import pandas as pd
from .remove_duplicates import remove_duplicates
import threading
from app.common.theme import COLORS, FONTS
from app.common.ui import build_tool_heading

class RemoveDuplicatesFrame(ctk.CTkFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self.file_path = tk.StringVar()
        self.output_dir = tk.StringVar()
        self.column_vars = {}
        self.columns = []
        self._build_ui()

    def _build_ui(self):
        build_tool_heading(self, "Excel Tools", "Remove Duplicate Rows", "Save a copy of the dataset with repeated rows removed.")

        ctk.CTkLabel(self, text="Select Excel/CSV file:", font=FONTS["body"]).pack(anchor="w", padx=20)
        file_row = ctk.CTkFrame(self, fg_color="transparent")
        file_row.pack(fill="x", padx=20, pady=5)
        ctk.CTkEntry(file_row, textvariable=self.file_path, height=30).pack(side="left", fill="x", expand=True, padx=(0,10))
        ctk.CTkButton(file_row, text="Browse", font=FONTS["btn"],
                      fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
                      command=self._browse_file).pack(side="right")

        ctk.CTkLabel(self, text="Columns (check to use; unchecked = entire row):", font=FONTS["body"]).pack(anchor="w", padx=20)
        self.cols_frame = ctk.CTkScrollableFrame(self, height=80)
        self.cols_frame.pack(fill="x", padx=20, pady=5)

        ctk.CTkLabel(self, text="Output folder:", font=FONTS["body"]).pack(anchor="w", padx=20)
        out_row = ctk.CTkFrame(self, fg_color="transparent")
        out_row.pack(fill="x", padx=20, pady=5)
        ctk.CTkEntry(out_row, textvariable=self.output_dir, height=30).pack(side="left", fill="x", expand=True, padx=(0,10))
        ctk.CTkButton(out_row, text="Browse", font=FONTS["btn"],
                      fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
                      command=lambda: self.output_dir.set(filedialog.askdirectory() or self.output_dir.get())).pack(side="right")

        self.progress = ctk.CTkProgressBar(self, mode="indeterminate", height=10)
        self.progress.pack_forget()

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=20, pady=15)
        ctk.CTkButton(btn_row, text="⚡ Remove Duplicates", font=FONTS["btn"],
                      fg_color=COLORS["success"], hover_color="#059669",
                      command=self._start).pack(side="left", padx=(0,10))
        ctk.CTkButton(btn_row, text="🗑️ Clear All", font=FONTS["btn"],
                      fg_color=COLORS["accent_light"], text_color=COLORS["text_light"],
                      hover_color="#CBD5E1", command=self._clear).pack(side="left")
        self.status = ctk.CTkLabel(self, text="", font=FONTS["body"], text_color=COLORS["muted"])
        self.status.pack(pady=10)

    def _browse_file(self):
        path = filedialog.askopenfilename(filetypes=[("Excel/CSV files", "*.xlsx *.xls *.csv")])
        if path:
            self.file_path.set(path)
            self._load_cols(path)

    def _load_cols(self, path):
        for w in self.cols_frame.winfo_children(): w.destroy()
        self.column_vars.clear()
        try:
            df = pd.read_csv(path, nrows=0) if path.endswith('.csv') else pd.read_excel(path, nrows=0)
            self.columns = list(df.columns)
        except: self.columns = []
        for col in self.columns:
            var = tk.BooleanVar()
            ctk.CTkCheckBox(self.cols_frame, text=col, variable=var).pack(anchor="w", pady=2)
            self.column_vars[col] = var

    def _clear(self):
        self.file_path.set(""); self.output_dir.set("")
        for w in self.cols_frame.winfo_children(): w.destroy()
        self.column_vars.clear(); self.columns.clear()
        self.status.configure(text=""); self.progress.pack_forget()

    def _start(self):
        if not self.file_path.get() or not self.output_dir.get():
            messagebox.showwarning("Missing", "File and output folder required.")
            return
        cols = [c for c, v in self.column_vars.items() if v.get()] or None
        self.progress.pack(fill="x", padx=20, pady=5)
        self.progress.start()
        self.status.configure(text="Removing duplicates...", text_color=COLORS["muted"])
        threading.Thread(target=self._run, args=(self.file_path.get(), self.output_dir.get(), cols), daemon=True).start()

    def _run(self, path, out, cols):
        success, msg = remove_duplicates(path, out, cols)
        self.after(0, lambda: self._done(success, msg))

    def _done(self, success, msg):
        self.progress.stop()
        self.progress.pack_forget()
        self.status.configure(text=f"✅ {msg}" if success else f"❌ {msg}",
                              text_color=COLORS["success"] if success else COLORS["danger"])
