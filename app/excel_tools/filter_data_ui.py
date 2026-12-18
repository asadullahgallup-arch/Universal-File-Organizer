import os, tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk
import pandas as pd
from .filter_data import filter_data
import threading
from app.common.theme import COLORS, FONTS
from app.common.ui import build_tool_heading

class FilterDataFrame(ctk.CTkFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self.file_path = tk.StringVar()
        self.output_dir = tk.StringVar()
        self.column = tk.StringVar()
        self.operator = tk.StringVar(value="equals")
        self.value = tk.StringVar()
        self._build_ui()

    def _build_ui(self):
        build_tool_heading(self, "Excel Tools", "Filter Data", "Keep rows that match the conditions you choose.")

        ctk.CTkLabel(self, text="Select Excel/CSV file:", font=FONTS["body"]).pack(anchor="w", padx=20)
        file_row = ctk.CTkFrame(self, fg_color="transparent")
        file_row.pack(fill="x", padx=20, pady=5)
        ctk.CTkEntry(file_row, textvariable=self.file_path, height=30).pack(side="left", fill="x", expand=True, padx=(0,10))
        ctk.CTkButton(file_row, text="Browse", font=FONTS["btn"],
                      fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
                      command=self._browse_file).pack(side="right")

        ctk.CTkLabel(self, text="Column:", font=FONTS["body"]).pack(anchor="w", padx=20)
        self.col_dd = ctk.CTkComboBox(self, values=[], variable=self.column, width=300)
        self.col_dd.pack(fill="x", padx=20, pady=5)

        ctk.CTkLabel(self, text="Condition:", font=FONTS["body"]).pack(anchor="w", padx=20)
        cond_frame = ctk.CTkFrame(self, fg_color="transparent")
        cond_frame.pack(fill="x", padx=20, pady=5)
        ops = ["equals", "not equals", "contains", "greater than", "less than", "starts with"]
        ctk.CTkComboBox(cond_frame, values=ops, variable=self.operator, width=150).pack(side="left", padx=(0,10))
        ctk.CTkEntry(cond_frame, textvariable=self.value, height=30, placeholder_text="Value").pack(side="left", fill="x", expand=True)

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
        ctk.CTkButton(btn_row, text="📋 Apply Filter", font=FONTS["btn"],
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
            try:
                df = pd.read_csv(path, nrows=0) if path.endswith('.csv') else pd.read_excel(path, nrows=0)
                cols = list(df.columns)
                self.col_dd.configure(values=cols)
                if cols: self.col_dd.set(cols[0])
            except: self.col_dd.configure(values=[])

    def _clear(self):
        self.file_path.set(""); self.output_dir.set(""); self.column.set("")
        self.col_dd.configure(values=[]); self.value.set(""); self.operator.set("equals")
        self.status.configure(text=""); self.progress.pack_forget()

    def _start(self):
        if not self.file_path.get() or not self.column.get() or not self.output_dir.get() or not self.value.get().strip():
            messagebox.showwarning("Missing", "All fields required.")
            return
        self.progress.pack(fill="x", padx=20, pady=5)
        self.progress.start()
        self.status.configure(text="Filtering...", text_color=COLORS["muted"])
        threading.Thread(target=self._run, args=(self.file_path.get(), self.column.get(), self.operator.get(), self.value.get().strip(), self.output_dir.get()), daemon=True).start()

    def _run(self, path, col, op, val, out):
        success, msg = filter_data(path, col, op, val, out)
        self.after(0, lambda: self._done(success, msg))

    def _done(self, success, msg):
        self.progress.stop()
        self.progress.pack_forget()
        self.status.configure(text=f"✅ {msg}" if success else f"❌ {msg}",
                              text_color=COLORS["success"] if success else COLORS["danger"])
