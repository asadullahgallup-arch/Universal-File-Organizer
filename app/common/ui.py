import customtkinter as ctk

from app.common.theme import COLORS, FONTS


def build_tool_heading(parent, category, title, description):
    """Place a consistent heading at the top of a tool screen."""
    heading = ctk.CTkFrame(parent, fg_color="transparent")
    heading.pack(fill="x", padx=18, pady=(12, 16))
    ctk.CTkLabel(heading, text=category.upper(), font=FONTS["eyebrow"],
                 text_color=COLORS["selection_text"]).pack(anchor="w")
    ctk.CTkLabel(heading, text=title, font=FONTS["title"],
                 text_color=(COLORS["text_light"], COLORS["text_dark"])).pack(anchor="w")
    ctk.CTkLabel(heading, text=description, font=FONTS["body"],
                 text_color=COLORS["muted"], wraplength=680, justify="left").pack(anchor="w", pady=(2, 0))
    return heading
