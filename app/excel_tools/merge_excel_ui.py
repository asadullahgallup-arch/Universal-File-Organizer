import os, tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk
from .merge_excel import merge_excel_files
import threading
from app.common.theme import COLORS, FONTS
from app.common.ui import build_tool_heading

class MergeExcelFrame(ctk.CTkFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self.file_paths = []
        self.output_dir = tk.StringVar()
        self.common_col = tk.StringVar()
        self._build_ui()

    def _build_ui(self):
        build_tool_heading(self, "Dataset Workflows", "Merge Datasets", "Combine multiple Excel or CSV datasets into one workbook.")
        ctk.CTkLabel(self, text="Select Excel/CSV files:", font=FONTS["body"]).pack(anchor="w", padx=20)
        btn_frame = ctk.CTkFrame(self, fg_color="transparent")
        btn_frame.pack(fill="x", padx=20, pady=5)
        ctk.CTkButton(btn_frame, text="Add Files", font=FONTS["btn"],
                      fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
                      command=self.add_files).pack(side="left", padx=(0,10))
        ctk.CTkButton(btn_frame, text="Clear List", font=FONTS["btn"],
                      fg_color=COLORS["accent_light"], text_color=COLORS["text_light"],
                      hover_color="#CBD5E1", command=self.clear_files).pack(side="left")
        self.listbox = tk.Listbox(self, height=6, selectmode=tk.MULTIPLE)
        self.listbox.pack(fill="x", padx=20, pady=5)

        ctk.CTkLabel(self, text="Output Folder:", font=FONTS["body"]).pack(anchor="w", padx=20)
        out_row = ctk.CTkFrame(self, fg_color="transparent")
        out_row.pack(fill="x", padx=20, pady=5)
        ctk.CTkEntry(out_row, textvariable=self.output_dir, height=30).pack(side="left", fill="x", expand=True, padx=(0,10))
        ctk.CTkButton(out_row, text="Browse", font=FONTS["btn"],
                      fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
                      command=self.browse_output).pack(side="right")

        ctk.CTkLabel(self, text="Merge by column (optional):", font=FONTS["body"]).pack(anchor="w", padx=20)
        ctk.CTkEntry(self, textvariable=self.common_col, height=30).pack(fill="x", padx=20, pady=5)

        self.progress = ctk.CTkProgressBar(self, mode="indeterminate", height=10)
        self.progress.pack_forget()

        btn_row = ctk.CTkFrame(self, fg_color="transparent")
        btn_row.pack(fill="x", padx=20, pady=15)
        ctk.CTkButton(btn_row, text="⚡ Merge Files", font=FONTS["btn"],
                      fg_color=COLORS["success"], hover_color="#059669",
                      command=self.start_merge).pack(side="left", padx=(0,10))
        ctk.CTkButton(btn_row, text="🗑️ Clear All", font=FONTS["btn"],
                      fg_color=COLORS["accent_light"], text_color=COLORS["text_light"],
                      hover_color="#CBD5E1", command=self.clear_all).pack(side="left")
        self.status = ctk.CTkLabel(self, text="", font=FONTS["body"], text_color=COLORS["muted"])
        self.status.pack(pady=10)

    def add_files(self):
        paths = filedialog.askopenfilenames(filetypes=[("Excel/CSV files", "*.xlsx *.xls *.csv")])
        for p in paths:
            if p not in self.file_paths:
                self.file_paths.append(p)
                self.listbox.insert(tk.END, os.path.basename(p))

    def clear_files(self):
        self.listbox.delete(0, tk.END)
        self.file_paths.clear()

    def browse_output(self):
        folder = filedialog.askdirectory()
        if folder: self.output_dir.set(folder)

    def clear_all(self):
        self.clear_files()
        self.output_dir.set("")
        self.common_col.set("")
        self.status.configure(text="")
        self.progress.pack_forget()

    def start_merge(self):
        if not self.file_paths:
            messagebox.showwarning("No Files", "Add at least one file.")
            return
        if not self.output_dir.get():
            messagebox.showwarning("No Output Folder", "Select an output folder.")
            return
        self.progress.pack(fill="x", padx=20, pady=5)
        self.progress.start()
        self.status.configure(text="Merging files...", text_color=COLORS["muted"])
        threading.Thread(target=self._run, args=(self.file_paths.copy(), self.output_dir.get(), self.common_col.get().strip() or None), daemon=True).start()

    def _run(self, files, out, col):
        success, msg = merge_excel_files(files, out, col)
        self.after(0, lambda: self._done(success, msg))

    def _done(self, success, msg):
        self.progress.stop()
        self.progress.pack_forget()
        self.status.configure(text=f"✅ {msg}" if success else f"❌ {msg}",
                              text_color=COLORS["success"] if success else COLORS["danger"])
