import customtkinter as ctk

from app.common.theme import COLORS, FONTS


def build_tool_heading(parent, category, title, description):
    """Place a consistent heading at the top of a tool screen."""
    heading = ctk.CTkFrame(parent, fg_color="transparent")
    heading.pack(fill="x", padx=18, pady=(18, 20))
    ctk.CTkFrame(heading, width=32, height=3, corner_radius=2,
                 fg_color=COLORS["primary"]).pack(anchor="w", pady=(0, 9))
    ctk.CTkLabel(heading, text=category.upper(), font=FONTS["eyebrow"],
                 text_color=COLORS["selection_text"]).pack(anchor="w")
    ctk.CTkLabel(heading, text=title, font=FONTS["title"],
                 text_color=(COLORS["text_light"], COLORS["text_dark"])).pack(anchor="w", pady=(2, 0))
    ctk.CTkLabel(heading, text=description, font=FONTS["body"],
                 text_color=COLORS["muted"], wraplength=680, justify="left").pack(anchor="w", pady=(3, 0))
    return heading


def form_card(parent, title, description=None):
    """Create a consistently styled section for tool inputs."""
    card = ctk.CTkFrame(parent, fg_color=(COLORS["card_light"], COLORS["card_dark"]),
                        border_width=1, border_color=COLORS["border"], corner_radius=12)
    card.pack(fill="x", padx=18, pady=7)
    ctk.CTkLabel(card, text=title, font=FONTS["heading"],
                 text_color=(COLORS["text_light"], COLORS["text_dark"])).pack(
                     anchor="w", padx=18, pady=(14, 2))
    if description:
        ctk.CTkLabel(card, text=description, font=FONTS["small"], text_color=COLORS["muted"],
                     wraplength=650, justify="left").pack(anchor="w", padx=18, pady=(0, 8))
    return card


def secondary_button(parent, text, command, width=90):
    return ctk.CTkButton(parent, text=text, command=command, width=width, height=32,
                         corner_radius=7, font=FONTS["btn"], fg_color="transparent",
                         border_width=1, border_color=COLORS["border"],
                         text_color=(COLORS["text_light"], COLORS["text_dark"]),
                         hover_color=COLORS["surface"])


def path_field(parent, label, variable, browse):
    row = ctk.CTkFrame(parent, fg_color="transparent")
    row.pack(fill="x", padx=18, pady=(4, 10))
    ctk.CTkLabel(row, text=label, font=FONTS["small"], text_color=COLORS["muted"]).pack(anchor="w")
    controls = ctk.CTkFrame(row, fg_color="transparent")
    controls.pack(fill="x", pady=(3, 0))
    ctk.CTkEntry(controls, textvariable=variable, height=34, corner_radius=7).pack(
        side="left", fill="x", expand=True, padx=(0, 8))
    secondary_button(controls, "Browse", browse).pack(side="right")
    return row
