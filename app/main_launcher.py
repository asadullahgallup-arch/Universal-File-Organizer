import os
import sys
import tkinter as tk
from tkinter import filedialog, messagebox
import customtkinter as ctk
from importlib.abc import MetaPathFinder
from importlib.util import spec_from_file_location, module_from_spec
import threading
import logging
import inspect
import webbrowser

# ---------- PATH CONFIG ----------
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(CURRENT_DIR)
for folder in [PROJECT_ROOT, CURRENT_DIR,
               os.path.join(CURRENT_DIR, 'common'),
               os.path.join(CURRENT_DIR, 'organizer'),
               os.path.join(CURRENT_DIR, 'separator')]:
    if folder not in sys.path:
        sys.path.insert(0, folder)

# ---------- APP IMPORTS ----------
from app.organizer.gui import UniversalFileOrganizer
from app.separator.separator import split_file_by_column, get_file_columns
from app.excel_tools.merge_excel_ui import MergeExcelFrame
from app.excel_tools.compare_excel_ui import CompareExcelFrame
from app.file_tools.client_file_prep_ui import ClientFilePrepFrame
from app.common.updater import UpdateChecker
from app.common.version import APP_VERSION, APP_BUILD
from app.common.theme import COLORS, FONTS
from app.common.ui import build_tool_heading
from app.common.branding import brand_asset, configure_windows_app_identity

org_params = list(inspect.signature(UniversalFileOrganizer.__init__).parameters.keys())
HAS_PARENT = len(org_params) >= 2

ctk.set_appearance_mode("System")
ctk.set_default_color_theme("blue")

LOG_FILE = os.path.join(CURRENT_DIR, "error.log")
logging.basicConfig(filename=LOG_FILE, level=logging.ERROR,
                    format="%(asctime)s - %(levelname)s - %(message)s")

class ResilientNamespaceInterceptor(MetaPathFinder):
    def find_spec(self, fullname, path, target=None):
        if fullname.startswith("app."):
            module_target = fullname.split(".")[-1]
            for folder in SEARCH_DIRECTORIES:
                potential_file_path = os.path.join(folder, f"{module_target}.py")
                if os.path.exists(potential_file_path):
                    return spec_from_file_location(fullname, potential_file_path)
        return None

sys.meta_path.insert(0, ResilientNamespaceInterceptor())


class BidirectionalScrollableFrame(ctk.CTkFrame):
    # (unchanged – used only for tool UIs like splitter)
    def __init__(self, parent, **kwargs):
        super().__init__(parent, fg_color="transparent", **kwargs)
        self.canvas = tk.Canvas(self, highlightthickness=0, bd=0,
                                bg=COLORS["bg_light"] if ctk.get_appearance_mode() == "Light" else COLORS["bg_dark"])
        self.canvas.pack(side="left", fill="both", expand=True)
        self.v_scrollbar = ctk.CTkScrollbar(self, orientation="vertical", command=self.canvas.yview, width=8)
        self.h_scrollbar = ctk.CTkScrollbar(self, orientation="horizontal", command=self.canvas.xview, width=8)
        self.canvas.configure(yscrollcommand=self._on_vertical_scroll,
                              xscrollcommand=self._on_horizontal_scroll)
        self.content_frame = ctk.CTkFrame(self.canvas, fg_color="transparent")
        self.content_window = self.canvas.create_window((0,0), window=self.content_frame, anchor="nw")
        self.content_frame.bind("<Configure>", self._on_content_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)
        self.canvas.bind("<Enter>", self._bind_mousewheel)
        self.canvas.bind("<Leave>", self._unbind_mousewheel)

    def _on_vertical_scroll(self, *args):
        self.v_scrollbar.set(*args)
        self._update_scrollbar_visibility()
    def _on_horizontal_scroll(self, *args):
        self.h_scrollbar.set(*args)
        self._update_scrollbar_visibility()
    def _update_scrollbar_visibility(self):
        bbox = self.canvas.bbox("all")
        if bbox:
            cw, ch = bbox[2]-bbox[0], bbox[3]-bbox[1]
            caw, cah = self.canvas.winfo_width(), self.canvas.winfo_height()
            self.v_scrollbar.pack(side="right", fill="y") if ch > cah else self.v_scrollbar.pack_forget()
            self.h_scrollbar.pack(side="bottom", fill="x") if cw > caw else self.h_scrollbar.pack_forget()
    def _on_content_configure(self, event=None):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        self._update_scrollbar_visibility()
    def _on_canvas_configure(self, event):
        self.canvas.itemconfig(self.content_window, width=event.width)
        self._update_scrollbar_visibility()
    def _bind_mousewheel(self, event):
        self.canvas.bind_all("<MouseWheel>", self._on_v_mouse)
        self.canvas.bind_all("<Shift-MouseWheel>", self._on_h_mouse)
    def _unbind_mousewheel(self, event):
        self.canvas.unbind_all("<MouseWheel>")
        self.canvas.unbind_all("<Shift-MouseWheel>")
    def _on_v_mouse(self, event):
        if self.v_scrollbar.winfo_ismapped():
            self.canvas.yview_scroll(int(-1*(event.delta/120)), "units")
    def _on_h_mouse(self, event):
        if self.h_scrollbar.winfo_ismapped():
            self.canvas.xview_scroll(int(-1*(event.delta/120)), "units")


class ApplicationHub:
    def __init__(self, root):
        self.root = root
        self.root.title("Survey Operations Toolkit")
        self.root.geometry("900x620")
        self.root.minsize(800, 550)
        self.root.app_hub = self
        try:
            self.root.iconbitmap(str(brand_asset("app.ico")))
        except tk.TclError:
            pass
        self._brand_logo = tk.PhotoImage(master=self.root, file=str(brand_asset("survey-mark-48.png")))

        self.appearance_mode = tk.StringVar(value="System")
        self.color_theme = tk.StringVar(value="blue")
        self.active_category = tk.StringVar(value="file_mgmt")

        self._build_main_layout()

    def clear_window(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    # Explicit method for the Organizer’s back button
    def show_launcher_dashboard(self):
        self._build_main_layout()

    # ---- Dashboard with unified panel and single outer scroll ----
    def _build_main_layout(self):
        self.clear_window()
        self.root.configure(fg_color=(COLORS["bg_light"], COLORS["bg_dark"]))

        header = ctk.CTkFrame(self.root, fg_color="transparent")
        header.pack(fill="x", padx=24, pady=(18, 14))
        ctk.CTkLabel(header, text="", image=self._brand_logo, width=48, height=48,
                     fg_color="transparent").pack(side="left", padx=(0, 12))
        brand = ctk.CTkFrame(header, fg_color="transparent")
        brand.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(brand, text="Survey Operations Toolkit", font=FONTS["title"],
                     text_color=(COLORS["text_light"], COLORS["text_dark"])).pack(anchor="w")
        ctk.CTkLabel(brand, text="File and spreadsheet workspace", font=FONTS["small"],
                     text_color=COLORS["muted"]).pack(anchor="w")
        ctk.CTkButton(header, text="Settings", font=FONTS["btn"], width=94, height=34,
                      fg_color="transparent", border_width=1, border_color=COLORS["border"],
                      text_color=(COLORS["text_light"], COLORS["text_dark"]), hover_color=COLORS["surface"],
                      command=self.show_settings).pack(side="right")

        panel = ctk.CTkFrame(self.root, fg_color=(COLORS["card_light"], COLORS["card_dark"]),
                             border_width=1, border_color=COLORS["border"], corner_radius=16)
        panel.pack(fill="both", expand=True, padx=24, pady=(0, 10))
        panel.grid_columnconfigure(0, minsize=184)
        panel.grid_columnconfigure(1, minsize=1)
        panel.grid_columnconfigure(2, weight=1)
        panel.grid_rowconfigure(0, weight=1)

        sidebar = ctk.CTkFrame(panel, fg_color="transparent")
        sidebar.grid(row=0, column=0, sticky="nsew", padx=12, pady=16)
        ctk.CTkLabel(sidebar, text="WORKSPACE", font=FONTS["eyebrow"],
                     text_color=COLORS["muted"]).pack(anchor="w", padx=10, pady=(4, 12))
        self._sidebar_buttons = {}
        for key, label in [("file_mgmt", "File Management"), ("excel_tools", "Dataset Workflows")]:
            btn = ctk.CTkButton(
                sidebar, text=label, font=FONTS["btn"], height=36, corner_radius=8,
                fg_color="transparent", text_color=(COLORS["text_light"], COLORS["text_dark"]),
                hover_color=COLORS["surface"], anchor="w",
                command=lambda k=key: self._switch_category(k),
            )
            btn.pack(fill="x", pady=3)
            self._sidebar_buttons[key] = btn

        ctk.CTkFrame(panel, width=1, fg_color=COLORS["border"], corner_radius=0).grid(
            row=0, column=1, sticky="ns", pady=16)
        self._content_frame = ctk.CTkScrollableFrame(panel, fg_color="transparent")
        self._content_frame.grid(row=0, column=2, sticky="nsew", padx=12, pady=12)
        ctk.CTkLabel(self.root, text=f"Version {APP_VERSION}  ·  {APP_BUILD}", font=FONTS["small"],
                     text_color=COLORS["muted"]).pack(anchor="w", padx=26, pady=(0, 10))
        self._switch_category(self.active_category.get())

    def _switch_category(self, category_key):
        for key, btn in self._sidebar_buttons.items():
            if key == category_key:
                btn.configure(fg_color=COLORS["selection"], text_color=COLORS["selection_text"])
            else:
                btn.configure(fg_color="transparent", text_color=(COLORS["text_light"], COLORS["text_dark"]))
        self.active_category.set(category_key)
        for widget in self._content_frame.winfo_children():
            widget.destroy()

        tools = self._get_tools_for_category(category_key)
        title, subtitle = {
            "file_mgmt": ("File Management", "Organize project files and prepare client deliverables."),
            "excel_tools": ("Dataset Workflows", "Split, combine, and reconcile multiple datasets."),
        }.get(category_key, ("Tools", "Choose a tool to get started."))
        ctk.CTkLabel(self._content_frame, text=title, font=FONTS["section"],
                     text_color=(COLORS["text_light"], COLORS["text_dark"])).pack(anchor="w", padx=8, pady=(4, 0))
        ctk.CTkLabel(self._content_frame, text=subtitle, font=FONTS["body"],
                     text_color=COLORS["muted"], wraplength=500, justify="left").pack(anchor="w", padx=8, pady=(2, 14))
        if not tools:
            ctk.CTkLabel(self._content_frame, text="No tools are available in this section.",
                         font=FONTS["body"], text_color=COLORS["muted"]).pack(pady=40)
            return

        for _, name, description, command in tools:
            card = ctk.CTkFrame(self._content_frame, corner_radius=12, fg_color="transparent",
                                border_width=1, border_color=COLORS["border"])
            card.pack(fill="x", padx=5, pady=5)
            card.grid_columnconfigure(1, weight=1)
            initials = "".join(word[0] for word in name.split()[:2]).upper()
            ctk.CTkLabel(card, text=initials, width=40, height=40, corner_radius=10,
                         fg_color=COLORS["selection"], text_color=COLORS["selection_text"],
                         font=FONTS["btn"]).grid(row=0, column=0, padx=(14, 12), pady=15)
            details = ctk.CTkFrame(card, fg_color="transparent")
            details.grid(row=0, column=1, sticky="ew", pady=12)
            ctk.CTkLabel(details, text=name, font=FONTS["heading"], anchor="w",
                         text_color=(COLORS["text_light"], COLORS["text_dark"])).pack(anchor="w")
            description_label = ctk.CTkLabel(details, text=description, font=FONTS["small"],
                                             text_color=COLORS["muted"], wraplength=320, justify="left", anchor="w")
            description_label.pack(anchor="w", pady=(2, 0))
            ctk.CTkButton(card, text="Open", font=FONTS["btn"], width=72, height=32, corner_radius=8,
                          fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
                          command=command).grid(row=0, column=2, padx=(12, 14), pady=12)

    def _get_tools_for_category(self, key):
        if key == "file_mgmt":
            return [
                ("📂", "File Organizer",
                 "Match spreadsheet rows to files, organize them into folders, and save an operation report.",
                 self.launch_file_organizer_interface),
                ("🏷️", "Client File Prep",
                 "Copy files or download dataset links using a client filename pattern, then review the operation report.",
                 self.launch_client_file_prep_interface),
            ]
        elif key == "excel_tools":
            return [
                ("📊", "Split Dataset",
                 "Create a separate Excel or CSV file for each value in a selected column.",
                 self.launch_file_separator_interface),
                ("🧩", "Merge Datasets",
                 "Combine multiple Excel or CSV files into one workbook, with an optional key column.",
                 self.launch_merge_excel_interface),
                ("🔍", "Reconcile Datasets",
                 "Review matching and unmatched records across two Excel or CSV files.",
                 self.launch_compare_excel_interface),
            ]
        return []

    # ---- Settings (unchanged) ----
    def _build_navigation(self):
        nav = ctk.CTkFrame(self.root, fg_color="transparent")
        nav.pack(fill="x", padx=24, pady=(12, 4))
        ctk.CTkButton(nav, text="← Dashboard", font=FONTS["small"], width=110, height=30,
                      fg_color="transparent", border_width=1, border_color=COLORS["border"],
                      text_color=COLORS["selection_text"], hover_color=COLORS["surface"],
                      command=self._build_main_layout).pack(anchor="w")

    def show_settings(self):
        self.clear_window()
        self._build_navigation()
        content = ctk.CTkScrollableFrame(self.root, fg_color="transparent")
        content.pack(fill="both", expand=True, padx=24, pady=(4, 12))
        ctk.CTkLabel(content, text="Settings", font=FONTS["title"],
                     text_color=(COLORS["text_light"], COLORS["text_dark"])).pack(anchor="w", padx=8)
        ctk.CTkLabel(content, text="Manage appearance and check for updates.", font=FONTS["body"],
                     text_color=COLORS["muted"]).pack(anchor="w", padx=8, pady=(0, 12))

        appearance = ctk.CTkFrame(content, fg_color=(COLORS["card_light"], COLORS["card_dark"]),
                                  border_width=1, border_color=COLORS["border"], corner_radius=12)
        appearance.pack(fill="x", padx=6, pady=6)
        ctk.CTkLabel(appearance, text="Appearance", font=FONTS["heading"],
                     text_color=(COLORS["text_light"], COLORS["text_dark"])).pack(anchor="w", padx=18, pady=(14, 8))
        ctk.CTkLabel(appearance, text="Appearance mode", font=FONTS["body"]).pack(anchor="w", padx=18)
        mode_dd = ctk.CTkComboBox(appearance, values=["System", "Light", "Dark"], variable=self.appearance_mode)
        mode_dd.pack(fill="x", padx=18, pady=(2, 8))
        mode_dd.set(self.appearance_mode.get())
        ctk.CTkLabel(appearance, text="Color theme", font=FONTS["body"]).pack(anchor="w", padx=18)
        color_dd = ctk.CTkComboBox(appearance, values=["blue", "green", "dark-blue"], variable=self.color_theme)
        color_dd.pack(fill="x", padx=18, pady=(2, 8))
        color_dd.set(self.color_theme.get())
        ctk.CTkButton(appearance, text="Apply Settings", font=FONTS["btn"],
                      fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
                      command=lambda: self.apply_global_settings(mode_dd.get(), color_dd.get())
                      ).pack(anchor="w", padx=18, pady=(4, 16))

        updates = ctk.CTkFrame(content, fg_color=(COLORS["card_light"], COLORS["card_dark"]),
                               border_width=1, border_color=COLORS["border"], corner_radius=12)
        updates.pack(fill="x", padx=6, pady=6)
        ctk.CTkLabel(updates, text="Updates", font=FONTS["heading"],
                     text_color=(COLORS["text_light"], COLORS["text_dark"])).pack(anchor="w", padx=18, pady=(14, 2))
        ctk.CTkLabel(updates, text="Check for a newer version of Survey Operations Toolkit.",
                     font=FONTS["small"], text_color=COLORS["muted"]).pack(anchor="w", padx=18, pady=(0, 8))
        ctk.CTkButton(updates, text="Check for Updates", font=FONTS["btn"],
                      fg_color="transparent", border_width=1, border_color=COLORS["border"],
                      text_color=COLORS["selection_text"], hover_color=COLORS["surface"],
                      command=self.check_for_updates).pack(anchor="w", padx=18, pady=(0, 16))

    def apply_global_settings(self, mode, color):
        ctk.set_appearance_mode(mode)
        ctk.set_default_color_theme(color)
        self.appearance_mode.set(mode)
        self.color_theme.set(color)
        messagebox.showinfo("Settings Applied", "The new appearance settings have been applied.")

    def check_for_updates(self, manual=True):
        threading.Thread(target=self._run_update_check, args=(manual,), daemon=True).start()
    def _run_update_check(self, manual):
        try:
            result = UpdateChecker().check(APP_VERSION)
            self.root.after(0, lambda: self._show_update_result(result, manual, None))
        except Exception as error:
            logging.error("Update check failed", exc_info=True)
            error_message = str(error)
            self.root.after(0, lambda: self._show_update_result(None, manual, error_message))
    def _show_update_result(self, result, manual, error):
        if error:
            if manual: messagebox.showwarning("Update check unavailable", error)
            return
        if result.get("available"):
            self._show_update_dialog(result)
        elif manual:
            messagebox.showinfo("Survey Operations Toolkit",
                                result.get("reason", "You already have the latest version."))

    def _show_update_dialog(self, result):
        dialog = ctk.CTkToplevel(self.root)
        dialog.title("Software Update")
        dialog.geometry("460x350")
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        body = ctk.CTkFrame(dialog, fg_color="transparent")
        body.pack(fill="both", expand=True, padx=22, pady=18)
        ctk.CTkLabel(body, text="Update available", font=FONTS["title"]).pack(anchor="w")
        ctk.CTkLabel(body, text=f"Version {result['latest_version']}  ·  Installed {APP_VERSION}",
                     font=FONTS["body"], text_color=COLORS["muted"]).pack(anchor="w", pady=(2, 12))
        ctk.CTkLabel(body, text="Release notes", font=FONTS["btn"]).pack(anchor="w")
        notes = ctk.CTkTextbox(body, height=125, wrap="word", font=FONTS["small"])
        notes.pack(fill="both", expand=True, pady=(4, 12))
        notes.insert("1.0", result.get("notes") or "No release notes provided.")
        notes.configure(state="disabled")
        ctk.CTkLabel(body, text="Run the installer after downloading to finish the update.",
                     font=FONTS["small"], text_color=COLORS["muted"]).pack(anchor="w")
        buttons = ctk.CTkFrame(body, fg_color="transparent")
        buttons.pack(fill="x", pady=(10, 0))
        ctk.CTkButton(buttons, text="Later", width=80, command=dialog.destroy,
                      fg_color="transparent", border_width=1, border_color=COLORS["border"]).pack(side="right", padx=(8, 0))

        def open_download():
            if result.get("download_url"):
                webbrowser.open(result["download_url"])
            dialog.destroy()

        ctk.CTkButton(buttons, text="Download installer", command=open_download,
                      state="normal" if result.get("download_url") else "disabled",
                      fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"]).pack(side="right")

    # ---- Tool launchers (unchanged) ----
    def launch_file_organizer_interface(self):
        if HAS_PARENT:
            self.clear_window()
            try:
                ctk.set_appearance_mode(self.appearance_mode.get())
                ctk.set_default_color_theme(self.color_theme.get())
                self.organizer_app = UniversalFileOrganizer(self.root)
            except Exception as e:
                logging.error("Failed to start Organizer", exc_info=True)
                messagebox.showerror("Error", f"Could not start Organizer:\n{e}")
        else:
            self.root.destroy()
            new_root = ctk.CTk()
            UniversalFileOrganizer()
            new_root.mainloop()

    def launch_file_separator_interface(self):
        self.clear_window()
        self._build_separator_ui()

    def launch_merge_excel_interface(self):
        self.clear_window()
        self._build_tool_wrapper(MergeExcelFrame)

    def launch_compare_excel_interface(self):
        self.clear_window()
        self._build_tool_wrapper(CompareExcelFrame)

    def launch_client_file_prep_interface(self):
        self.clear_window()
        self._build_tool_wrapper(ClientFilePrepFrame)

    def _build_tool_wrapper(self, frame_class):
        self._build_navigation()
        tool = frame_class(self.root)
        tool.configure(fg_color="transparent")
        tool.pack(fill="both", expand=True, padx=20, pady=(0, 16))

    def _build_separator_ui(self):
        self._build_navigation()
        build_tool_heading(self.root, "Dataset Workflows", "Split Dataset", "Create a separate file for each value in a selected column.")

        card_frame = BidirectionalScrollableFrame(self.root, corner_radius=14, border_width=1,
                                                  border_color=(COLORS["accent_light"], COLORS["accent_dark"]))
        card_frame.pack(fill="both", expand=True, padx=40, pady=(0,10))
        cf = card_frame.content_frame

        ctk.CTkLabel(cf, text="Select Master Dataset (Excel or CSV file):", font=FONTS["body"]).pack(anchor="w", padx=25, pady=(20,0))
        file_frame = ctk.CTkFrame(cf, fg_color="transparent")
        file_frame.pack(fill="x", padx=25, pady=5)

        self.file_entry = ctk.CTkEntry(file_frame, height=35, corner_radius=8,
                                       placeholder_text="Browse a master datasheet location...")
        self.file_entry.pack(side="left", fill="x", expand=True, padx=(0,10))

        def browse_file():
            path = filedialog.askopenfilename(filetypes=[("Data Files", "*.xlsx *.xls *.csv")])
            if path:
                self.file_entry.delete(0, tk.END)
                self.file_entry.insert(0, path)
                default_dir = os.path.dirname(path)
                self.dest_entry.delete(0, tk.END)
                self.dest_entry.insert(0, default_dir)
                columns = get_file_columns(path)
                if columns:
                    self.column_dropdown.configure(values=columns)
                    self.column_dropdown.set(columns[0])
                else:
                    self.column_dropdown.configure(values=["No columns found"])
                    self.column_dropdown.set("No columns found")

        ctk.CTkButton(file_frame, text="Browse File", font=FONTS["btn"],
                      fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
                      command=browse_file).pack(side="right")

        ctk.CTkLabel(cf, text="Select Destination Folder (Where to save split files):", font=FONTS["body"]).pack(anchor="w", padx=25, pady=(15,0))
        dest_frame = ctk.CTkFrame(cf, fg_color="transparent")
        dest_frame.pack(fill="x", padx=25, pady=5)

        self.dest_entry = ctk.CTkEntry(dest_frame, height=35, corner_radius=8,
                                       placeholder_text="Choose output directory location...")
        self.dest_entry.pack(side="left", fill="x", expand=True, padx=(0,10))

        def browse_destination():
            folder_path = filedialog.askdirectory()
            if folder_path:
                self.dest_entry.delete(0, tk.END)
                self.dest_entry.insert(0, folder_path)

        ctk.CTkButton(dest_frame, text="Browse Folder", font=FONTS["btn"],
                      fg_color=COLORS["primary"], hover_color=COLORS["primary_hover"],
                      command=browse_destination).pack(side="right")

        ctk.CTkLabel(cf, text="Select Categorization Column (Automated Dropdown):", font=FONTS["body"]).pack(anchor="w", padx=25, pady=(15,0))
        self.column_dropdown = ctk.CTkComboBox(cf, height=35, corner_radius=8,
                                               values=["Please browse and select a file first..."])
        self.column_dropdown.pack(fill="x", padx=25, pady=5)

        self.progress_bar = ctk.CTkProgressBar(cf, mode="indeterminate", height=10)
        self.progress_bar.pack_forget()

        btn_frame = ctk.CTkFrame(cf, fg_color="transparent")
        btn_frame.pack(fill="x", padx=25, pady=15)

        self.btn_process = ctk.CTkButton(
            btn_frame, text="⚡  Execute Split", font=FONTS["btn"],
            fg_color=COLORS["success"], hover_color="#059669",
            command=self._start_splitting
        )
        self.btn_process.pack(side="left", padx=(0,15))

        ctk.CTkButton(
            btn_frame, text="🗑️  Clear All", font=FONTS["btn"],
            fg_color=COLORS["accent_light"], text_color=COLORS["text_light"],
            hover_color="#CBD5E1", command=self._clear_splitter_form
        ).pack(side="left")

        self.status_label = ctk.CTkLabel(
            self.root, text="", font=FONTS["body"], text_color=COLORS["muted"]
        )
        self.status_label.pack(side="bottom", fill="x", padx=20, pady=10)

    # ---- Splitter methods (unchanged) ----
    def _start_splitting(self):
        master_file_path = self.file_entry.get()
        target_column_name = self.column_dropdown.get()
        custom_output_dir = self.dest_entry.get()

        if not master_file_path or not custom_output_dir or \
           "select a file" in target_column_name or "No columns" in target_column_name:
            messagebox.showwarning("Incomplete Fields",
                                   "Please make sure to select a file, a valid destination folder, and a splitting column.")
            return

        self.btn_process.configure(state="disabled", text="Processing...")
        self.progress_bar.pack(fill="x", padx=25, pady=(15,0))
        self.progress_bar.start()
        self.status_label.configure(text="Processing file operations, please wait...", text_color=COLORS["muted"])

        threading.Thread(target=self._run_split_thread_wrapper, daemon=True).start()

    def _run_split_thread_wrapper(self):
        master_file_path = self.file_entry.get()
        target_column_name = self.column_dropdown.get()
        custom_output_dir = self.dest_entry.get()

        try:
            success, msg = split_file_by_column(master_file_path, target_column_name, custom_output_dir)
        except Exception as e:
            success = False
            msg = f"Unexpected processing error: {str(e)}"
            logging.error(f"Data separation core exception failure for {master_file_path}: {e}", exc_info=True)

        self.root.after(0, lambda: self._on_split_complete(success, msg))

    def _on_split_complete(self, success, msg):
        self.progress_bar.stop()
        self.progress_bar.pack_forget()
        self.btn_process.configure(state="normal", text="⚡  Execute Split")

        if success:
            self.status_label.configure(text=f"✅ {msg}", text_color=COLORS["success"])
        else:
            self.status_label.configure(text=f"❌ {msg}", text_color=COLORS["danger"])

    def _clear_splitter_form(self):
        self.file_entry.delete(0, tk.END)
        self.dest_entry.delete(0, tk.END)
        self.column_dropdown.configure(values=["Please browse and select a file first..."])
        self.column_dropdown.set("Please browse and select a file first...")
        self.status_label.configure(text="")
        self.progress_bar.stop()
        self.progress_bar.pack_forget()
        self.btn_process.configure(state="normal", text="⚡  Execute Split")


if __name__ == "__main__":
    configure_windows_app_identity()
    window = ctk.CTk()
    ApplicationHub(window)
    window.mainloop()
