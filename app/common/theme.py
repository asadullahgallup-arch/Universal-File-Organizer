# app/common/theme.py
COLORS = {
    "primary": "#1764C0",
    "primary_hover": "#124F9B",
    "success": "#10B981",
    "warning": "#F59E0B",
    "danger": "#EF4444",
    "bg_light": "#F4F6F9",
    "bg_dark": "#111923",
    "card_light": "#FFFFFF",
    "card_dark": "#1B2634",
    "text_light": "#182B43",
    "text_dark": "#E5EDF6",
    "muted": ("#566A81", "#A9BBD0"),
    "accent_light": "#E2E8F0",
    "accent_dark": "#304156",
    "surface": ("#F7F9FC", "#172333"),
    "border": ("#DCE3EC", "#304156"),
    "segment": ("#52677F", "#304156"),
    "selection": ("#E8F1FC", "#243C60"),
    "selection_text": ("#17559D", "#A9C8FF"),
    "sidebar": "#142B45",
    "sidebar_muted": "#A6B9D0",
    "sidebar_active": "#24496F",
}

ACCENTS = {
    "blue": {
        "primary": "#1764C0", "primary_hover": "#124F9B",
        "selection": ("#E8F1FC", "#243C60"), "selection_text": ("#17559D", "#A9C8FF"),
        "sidebar_active": "#24496F",
    },
    "green": {
        "primary": "#13765B", "primary_hover": "#0D5D47",
        "selection": ("#E3F3ED", "#21463E"), "selection_text": ("#11654D", "#91DFC6"),
        "sidebar_active": "#24574D",
    },
    "dark-blue": {
        "primary": "#344F83", "primary_hover": "#263D69",
        "selection": ("#E8ECF7", "#303B58"), "selection_text": ("#304A80", "#B8C8F3"),
        "sidebar_active": "#344563",
    },
}


def apply_accent(name):
    """Update the shared palette used by newly rendered screens."""
    COLORS.update(ACCENTS.get(name, ACCENTS["blue"]))
FONTS = {
    "hero": ("Segoe UI Semibold", 30),
    "title": ("Segoe UI Semibold", 24),
    "section": ("Segoe UI Semibold", 21),
    "eyebrow": ("Segoe UI", 11, "bold"),
    "heading": ("Segoe UI Semibold", 17),
    "body": ("Segoe UI", 13),
    "small": ("Segoe UI", 12),
    "btn": ("Segoe UI", 13, "bold"),
}
