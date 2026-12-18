import json
import os
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path

import customtkinter as ctk

from app.common.theme import COLORS, FONTS
from app.file_tools.client_files import (
    build_download_plan,
    build_local_plan,
    execute_plan,
    get_sheet_names,
    load_dataset,
)

class ClientFilePrepFrame(ctk.CTkFrame):
    """Prepare renamed file copies from a folder or direct dataset URLs."""

    def __init__(self, parent, **kwargs):
        kwargs.setdefault("fg_color", "transparent")
        super().__init__(parent, **kwargs)
        self.mode = tk.StringVar(value="local")
        self.dataset_path = tk.StringVar()
        self.sheet = tk.StringVar()
        self.source_folder = tk.StringVar()
        self.output_folder = tk.StringVar()
        self.match_column = tk.StringVar()
        self.url_column = tk.StringVar()
        self.name_pattern = tk.StringVar(value="{Client ID}_{Brand}_{Model}")
        self.dataframe = None
        self.plan = []
        self.profiles = self._read_profiles()
        self._build_ui()

    def _build_ui(self):
        content = ctk.CTkScrollableFrame(self, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=12, pady=4)

        ctk.CTkLabel(content, text="FILE MANAGEMENT", font=FONTS["eyebrow"],
                     text_color=COLORS["selection_text"]).pack(anchor="w", padx=8, pady=(8, 0))
        ctk.CTkLabel(content, text="Client File Prep", font=FONTS["title"],
                     text_color=(COLORS["text_light"], COLORS["text_dark"])).pack(anchor="w", padx=8)
        ctk.CTkLabel(content, text="Prepare client filenames from a folder or direct download links.",
                     font=FONTS["body"], text_color=COLORS["muted"]).pack(anchor="w", padx=8, pady=(0, 12))

        input_card = self._section(content, "1", "Source files", "Choose a dataset and where its files come from.")
        self._path_row(input_card, "Excel or CSV dataset", self.dataset_path, self._browse_dataset, "Browse dataset")

        self.sheet_row = ctk.CTkFrame(input_card, fg_color="transparent")
        self.sheet_row.pack(fill="x", padx=18, pady=4)
        ctk.CTkLabel(self.sheet_row, text="Worksheet", width=150, anchor="w", font=FONTS["body"]).pack(side="left")
        self.sheet_dropdown = ctk.CTkComboBox(self.sheet_row, values=[], variable=self.sheet,
                                              command=lambda _: self._load_selected_sheet())
        self.sheet_dropdown.pack(side="left", fill="x", expand=True)
        self.sheet_row.pack_forget()

        ctk.CTkLabel(input_card, text="File source", font=FONTS["body"]).pack(anchor="w", padx=18, pady=(8, 2))
        self.mode_control = ctk.CTkSegmentedButton(
            input_card, values=["Files from folder", "Download from links"], command=self._on_mode_change,
            selected_color=COLORS["primary"], selected_hover_color=COLORS["primary_hover"],
            unselected_color=COLORS["segment"], unselected_hover_color=COLORS["primary_hover"], text_color="white",
        )
        self.mode_control.pack(anchor="w", padx=18, pady=(0, 6))
        self.mode_control.set("Files from folder")

        self.source_fields = ctk.CTkFrame(input_card, fg_color="transparent")
        self.source_fields.pack(fill="x", pady=(0, 6))
        self.source_row = ctk.CTkFrame(self.source_fields, fg_color="transparent")
        self.source_row.pack(fill="x", padx=18, pady=4)
        ctk.CTkLabel(self.source_row, text="Colleague files folder", width=150, anchor="w", font=FONTS["body"]).pack(side="left")
        ctk.CTkEntry(self.source_row, textvariable=self.source_folder, height=32).pack(side="left", fill="x", expand=True, padx=(0, 8))
        ctk.CTkButton(self.source_row, text="Browse", width=96, command=self._browse_source).pack(side="right")
        self.match_row = self._column_row(self.source_fields, "Match original filename", self.match_column)
        self.url_row = self._column_row(self.source_fields, "Download link column", self.url_column)
        self.url_row.pack_forget()

        format_card = self._section(content, "2", "Filename format", "Use spreadsheet columns to define the client name.")
        self.pattern_label = ctk.CTkLabel(format_card, text="Name pattern", font=FONTS["body"])
        self.pattern_label.pack(anchor="w", padx=18, pady=(4, 2))
        ctk.CTkEntry(format_card, textvariable=self.name_pattern, height=34,
                     placeholder_text="Example: {Client ID}_{Brand}_{Model}").pack(fill="x", padx=18, pady=(0, 4))
        self.columns_hint = ctk.CTkLabel(format_card, text="Load a dataset to see available column names.",
                                         font=FONTS["small"], text_color=COLORS["muted"], anchor="w", justify="left", wraplength=700)
        self.columns_hint.pack(fill="x", padx=18, pady=(0, 3))
        ctk.CTkLabel(format_card, text="Use {Column Name} placeholders. The original extension is retained.",
                     font=FONTS["small"], text_color=COLORS["muted"], wraplength=700, justify="left").pack(anchor="w", padx=18)

        profile_row = ctk.CTkFrame(format_card, fg_color="transparent")
        profile_row.pack(fill="x", padx=18, pady=(10, 14))
        self.profile_name = tk.StringVar()
        ctk.CTkEntry(profile_row, textvariable=self.profile_name, height=32,
                     placeholder_text="Client profile name").pack(side="left", fill="x", expand=True, padx=(0, 8))
        ctk.CTkButton(profile_row, text="Save Format", width=100,
                      command=self._save_profile).pack(side="left", padx=(0, 8))
        self.profile_choice = tk.StringVar()
        self.profile_dropdown = ctk.CTkComboBox(profile_row, values=list(self.profiles),
                                                variable=self.profile_choice, width=130)
        self.profile_dropdown.pack(side="left", padx=(0, 8))
        ctk.CTkButton(profile_row, text="Load", width=60, command=self._load_profile).pack(side="left")

        output_card = self._section(content, "3", "Output", "Choose a destination, then preview or prepare the files.")
        self._path_row(output_card, "Save prepared files to", self.output_folder, self._browse_output, "Choose folder")
        actions = ctk.CTkFrame(output_card, fg_color="transparent")
        actions.pack(fill="x", padx=18, pady=(8, 14))
        ctk.CTkButton(actions, text="Preview Names", font=FONTS["btn"], fg_color="transparent",
                      border_width=1, border_color=COLORS["border"],
                      text_color=(COLORS["text_light"], COLORS["text_dark"]), hover_color=COLORS["surface"],
                      command=self._preview).pack(side="left", padx=(0, 8))
        self.prepare_button = ctk.CTkButton(actions, text="Prepare Files", font=FONTS["btn"],
                                            fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
                                            command=self._prepare)
        self.prepare_button.pack(side="left")
        self.progress = ctk.CTkProgressBar(output_card, mode="indeterminate", height=9)
        self.progress.pack_forget()

        preview_card = self._section(content, "4", "Preview and results", "Review proposed names and any conflicts here.")
        table_frame = ctk.CTkFrame(preview_card, fg_color="transparent")
        table_frame.pack(fill="both", expand=True, padx=18, pady=(4, 6))
        columns = ("row", "source", "name", "status")
        dark = ctk.get_appearance_mode() == "Dark"
        style = ttk.Style(self)
        style.configure("ClientPrep.Treeview", background=COLORS["card_dark"] if dark else COLORS["card_light"],
                        foreground=COLORS["text_dark"] if dark else COLORS["text_light"],
                        fieldbackground=COLORS["card_dark"] if dark else COLORS["card_light"])
        style.configure("ClientPrep.Treeview.Heading", background=COLORS["accent_dark"] if dark else COLORS["accent_light"],
                        foreground=COLORS["text_dark"] if dark else COLORS["text_light"])
        style.map("ClientPrep.Treeview", background=[("selected", COLORS["primary"])], foreground=[("selected", "white")])
        self.table = ttk.Treeview(table_frame, columns=columns, show="headings", height=7, style="ClientPrep.Treeview")
        for key, title, width in [
            ("row", "Row", 48), ("source", "Source file or link", 270),
            ("name", "Proposed filename", 220), ("status", "Status", 170),
        ]:
            self.table.heading(key, text=title)
            self.table.column(key, width=width, minwidth=48, stretch=(key != "row"))
        ybar = ttk.Scrollbar(table_frame, orient="vertical", command=self.table.yview)
        xbar = ttk.Scrollbar(table_frame, orient="horizontal", command=self.table.xview)
        self.table.configure(yscrollcommand=ybar.set, xscrollcommand=xbar.set)
        self.table.grid(row=0, column=0, sticky="nsew")
        ybar.grid(row=0, column=1, sticky="ns")
        xbar.grid(row=1, column=0, sticky="ew")
        table_frame.grid_columnconfigure(0, weight=1)
        table_frame.grid_rowconfigure(0, weight=1)
        self.status = ctk.CTkLabel(preview_card, text="Original files are preserved. Conflicting names are skipped and listed in the report.",
                                    font=FONTS["small"], text_color=COLORS["muted"], anchor="w", justify="left", wraplength=700)
        self.status.pack(fill="x", padx=18, pady=(2, 14))

    def _section(self, parent, number, title, description):
        card = ctk.CTkFrame(parent, fg_color=(COLORS["card_light"], COLORS["card_dark"]),
                            border_width=1, border_color=COLORS["border"], corner_radius=12)
        card.pack(fill="x", padx=6, pady=6)
        heading = ctk.CTkFrame(card, fg_color="transparent")
        heading.pack(fill="x", padx=18, pady=(14, 8))
        ctk.CTkLabel(heading, text=number, width=28, height=28, corner_radius=8,
                     fg_color=COLORS["selection"], text_color=COLORS["selection_text"],
                     font=FONTS["btn"]).pack(side="left", padx=(0, 10))
        labels = ctk.CTkFrame(heading, fg_color="transparent")
        labels.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(labels, text=title, font=FONTS["heading"],
                     text_color=(COLORS["text_light"], COLORS["text_dark"])).pack(anchor="w")
        ctk.CTkLabel(labels, text=description, font=FONTS["small"],
                     text_color=COLORS["muted"]).pack(anchor="w")
        return card

    def _path_row(self, parent, label, variable, command, button_text):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=4)
        ctk.CTkLabel(row, text=label, width=150, anchor="w", font=FONTS["body"]).pack(side="left")
        ctk.CTkEntry(row, textvariable=variable, height=32).pack(side="left", fill="x", expand=True, padx=(0, 8))
        ctk.CTkButton(row, text=button_text, width=110, command=command).pack(side="right")
        return row

    def _column_row(self, parent, label, variable):
        row = ctk.CTkFrame(parent, fg_color="transparent")
        row.pack(fill="x", padx=18, pady=4)
        ctk.CTkLabel(row, text=label, width=150, anchor="w", font=FONTS["body"]).pack(side="left")
        dropdown = ctk.CTkComboBox(row, values=[], variable=variable)
        dropdown.pack(side="left", fill="x", expand=True)
        if "match_column_dropdown" not in self.__dict__ and label.startswith("Match"):
            self.match_column_dropdown = dropdown
        if label.startswith("Download"):
            self.url_column_dropdown = dropdown
        return row

    def _browse_dataset(self):
        path = filedialog.askopenfilename(filetypes=[("Excel and CSV", "*.xlsx *.xlsm *.xls *.csv")])
        if not path:
            return
        self.dataset_path.set(path)
        try:
            sheets = get_sheet_names(path)
            if sheets:
                self.sheet_row.pack(fill="x", padx=0, pady=4, before=self.mode_control)
                self.sheet_dropdown.configure(values=sheets)
                self.sheet.set(sheets[0])
            else:
                self.sheet_row.pack_forget()
                self.sheet.set("")
            self._load_selected_sheet()
        except Exception as error:
            self.dataframe = None
            messagebox.showerror("Could not read dataset", str(error))

    def _load_selected_sheet(self):
        path = self.dataset_path.get().strip()
        if not path:
            return
        try:
            self.dataframe = load_dataset(path, self.sheet.get() or None)
            columns = [str(column) for column in self.dataframe.columns]
            self.match_column_dropdown.configure(values=columns)
            self.url_column_dropdown.configure(values=columns)
            if columns:
                self.match_column.set(columns[0])
                self.url_column.set(columns[0])
                self.columns_hint.configure(text="Available columns: " + ", ".join("{" + c + "}" for c in columns))
            else:
                self.columns_hint.configure(text="No columns found in this dataset.")
            self.plan = []
            self._clear_table()
        except Exception as error:
            self.dataframe = None
            messagebox.showerror("Could not read dataset", str(error))

    def _on_mode_change(self, value):
        is_local = value == "Files from folder"
        self.mode.set("local" if is_local else "download")
        if is_local:
            self.url_row.pack_forget()
            self.source_row.pack(fill="x", padx=18, pady=4)
            self.match_row.pack(fill="x", padx=18, pady=4)
        else:
            self.source_row.pack_forget()
            self.match_row.pack_forget()
            self.url_row.pack(fill="x", padx=18, pady=4)
        self.plan = []
        self._clear_table()

    def _browse_source(self):
        path = filedialog.askdirectory()
        if path:
            self.source_folder.set(path)

    @staticmethod
    def _profile_path():
        app_data = Path(os.environ.get("APPDATA", str(Path.home())))
        return app_data / "Survey Operations Toolkit" / "client_file_profiles.json"

    def _read_profiles(self):
        try:
            with self._profile_path().open("r", encoding="utf-8") as stream:
                data = json.load(stream)
            return data if isinstance(data, dict) else {}
        except (OSError, ValueError):
            return {}

    def _save_profile(self):
        name = self.profile_name.get().strip()
        if not name:
            messagebox.showwarning("Name this format", "Enter a client or profile name before saving.")
            return
        self.profiles[name] = {
            "name_pattern": self.name_pattern.get().strip(),
            "match_column": self.match_column.get().strip(),
            "url_column": self.url_column.get().strip(),
        }
        path = self._profile_path()
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("w", encoding="utf-8") as stream:
                json.dump(self.profiles, stream, ensure_ascii=False, indent=2)
            self.profile_dropdown.configure(values=list(self.profiles))
            self.profile_choice.set(name)
            self.status.configure(text=f"Saved client filename format: {name}", text_color=COLORS["success"])
        except OSError as error:
            messagebox.showerror("Could not save format", str(error))

    def _load_profile(self):
        name = self.profile_choice.get()
        profile = self.profiles.get(name)
        if not profile:
            messagebox.showwarning("Choose a format", "Select a saved client format first.")
            return
        if not isinstance(profile, dict):
            messagebox.showerror("Invalid saved format", "This saved profile is not valid. Save it again to replace it.")
            return
        self.profile_name.set(name)
        self.name_pattern.set(profile.get("name_pattern", ""))
        if profile.get("match_column") in self.match_column_dropdown.cget("values"):
            self.match_column.set(profile["match_column"])
        if profile.get("url_column") in self.url_column_dropdown.cget("values"):
            self.url_column.set(profile["url_column"])
        self.status.configure(text=f"Loaded client filename format: {name}", text_color=COLORS["primary"])

    def _browse_output(self):
        path = filedialog.askdirectory()
        if path:
            self.output_folder.set(path)

    def _build_plan(self):
        if self.dataframe is None:
            raise ValueError("Choose a readable Excel or CSV dataset first.")
        template = self.name_pattern.get().strip()
        if self.mode.get() == "local":
            return build_local_plan(self.dataframe, self.source_folder.get(), self.match_column.get(),
                                    template, self.output_folder.get() or None)
        return build_download_plan(self.dataframe, self.url_column.get(), template, self.output_folder.get() or None)

    def _preview(self):
        try:
            self.plan = self._build_plan()
            self._show_plan(self.plan)
            ready = sum(str(item["status"]).startswith(("Ready",)) for item in self.plan)
            self.status.configure(text=f"Preview ready: {len(self.plan)} entries, {ready} ready to prepare.",
                                  text_color=COLORS["primary"])
        except Exception as error:
            messagebox.showwarning("Check setup", str(error))

    def _prepare(self):
        if not self.output_folder.get().strip():
            messagebox.showwarning("Choose output folder", "Select a folder for the prepared files.")
            return
        try:
            self.plan = self._build_plan()
        except Exception as error:
            messagebox.showwarning("Check setup", str(error))
            return
        ready = [item for item in self.plan if item["status"].startswith("Ready")]
        if not ready:
            self._show_plan(self.plan)
            messagebox.showinfo("Nothing to prepare", "There are no valid file rows. Review the preview statuses.")
            return
        if not messagebox.askyesno("Prepare client files", f"Prepare {len(ready)} file(s) in the selected output folder?"):
            return
        self.prepare_button.configure(state="disabled", text="Working...")
        self.progress.pack(fill="x", padx=18, pady=(0, 8))
        self.progress.start()
        self.status.configure(text="Preparing files. Please wait...", text_color=COLORS["muted"])
        mode = self.mode.get()
        output = self.output_folder.get().strip()
        self.plan = [dict(item) for item in self.plan]
        threading.Thread(target=self._run_prepare, args=(self.plan, output, mode), daemon=True).start()

    def _run_prepare(self, plan, output, mode):
        try:
            results, report = execute_plan(plan, output, mode)
            self.after(0, lambda: self._finish_prepare(results, report))
        except Exception as error:
            self.after(0, lambda error=error: self._finish_error(error))

    def _finish_prepare(self, results, report):
        self.progress.stop()
        self.progress.pack_forget()
        self.prepare_button.configure(state="normal", text="Prepare Files")
        self._show_plan(results)
        completed = sum(item["status"] in {"Copied", "Downloaded"} for item in results)
        other = len(results) - completed
        self.status.configure(text=f"Prepared {completed} file(s), {other} skipped or failed. Report: {report}",
                              text_color=COLORS["warning"] if other else COLORS["success"])

    def _finish_error(self, error):
        self.progress.stop()
        self.progress.pack_forget()
        self.prepare_button.configure(state="normal", text="Prepare Files")
        self.status.configure(text="Preparation failed: " + str(error), text_color=COLORS["danger"])

    def _show_plan(self, plan):
        self._clear_table()
        for item in plan:
            source = str(item.get("source", ""))
            self.table.insert("", "end", values=(item.get("row", ""), source, item.get("name", ""), item.get("status", "")))

    def _clear_table(self):
        for item in self.table.get_children():
            self.table.delete(item)
