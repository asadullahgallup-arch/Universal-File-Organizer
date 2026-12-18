import os, tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk
from .merge_excel import merge_excel_files
import threading
from app.common.theme import COLORS, FONTS
from app.common.ui import build_tool_heading, form_card, path_field, secondary_button

class MergeExcelFrame(ctk.CTkFrame):
    def __init__(self, parent, **kwargs):
        super().__init__(parent, **kwargs)
        self.file_paths = []
        self.output_dir = tk.StringVar()
        self.common_col = tk.StringVar()
        self._build_ui()

    def _build_ui(self):
        content = ctk.CTkScrollableFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True)
        build_tool_heading(content, "Dataset Workflows", "Merge Datasets",
                           "Combine multiple Excel or CSV datasets into one workbook.")
        sources = form_card(content, "Source files", "Add the workbooks or CSV files to combine.")
        buttons = ctk.CTkFrame(sources, fg_color="transparent")
        buttons.pack(fill="x", padx=18, pady=(4, 6))
        secondary_button(buttons, "Add files", self.add_files).pack(side="left", padx=(0, 8))
        secondary_button(buttons, "Clear list", self.clear_files).pack(side="left")
        dark = ctk.get_appearance_mode() == "Dark"
        self.listbox = tk.Listbox(sources, height=5, selectmode=tk.MULTIPLE, relief="flat",
                                  highlightthickness=1, highlightbackground=COLORS["border"][1 if dark else 0],
                                  background=COLORS["surface"][1 if dark else 0],
                                  foreground=COLORS["text_dark"] if dark else COLORS["text_light"],
                                  selectbackground=COLORS["primary"], font=FONTS["small"])
        self.listbox.pack(fill="x", padx=18, pady=(0, 14))
        options = form_card(content, "Merge settings", "A common column is optional.")
        ctk.CTkLabel(options, text="Common column", font=FONTS["small"],
                     text_color=COLORS["muted"]).pack(anchor="w", padx=18)
        ctk.CTkEntry(options, textvariable=self.common_col, height=34, corner_radius=7).pack(
            fill="x", padx=18, pady=(3, 8))
        path_field(options, "Output folder", self.output_dir, self.browse_output)
        actions = ctk.CTkFrame(content, fg_color="transparent")
        actions.pack(fill="x", padx=18, pady=(12, 4))
        ctk.CTkButton(actions, text="Merge files", font=FONTS["btn"], height=36,
                      fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
                      command=self.start_merge).pack(side="left", padx=(0, 8))
        secondary_button(actions, "Clear all", self.clear_all).pack(side="left")
        self.progress = ctk.CTkProgressBar(content, mode="indeterminate", height=8)
        self.status = ctk.CTkLabel(content, text="", font=FONTS["small"],
                                   text_color=COLORS["muted"], wraplength=650, justify="left")
        self.status.pack(anchor="w", padx=18, pady=8)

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
        self.status.configure(text=f"Completed · {msg}" if success else f"Failed · {msg}",
                              text_color=COLORS["success"] if success else COLORS["danger"])
