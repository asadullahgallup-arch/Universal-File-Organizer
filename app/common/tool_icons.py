"""Small line icons for the workspace navigation."""

import tkinter as tk


def tool_icon(parent, kind, background, foreground):
    canvas = tk.Canvas(parent, width=40, height=40, bg=background,
                       highlightthickness=0, borderwidth=0)

    def line(*points):
        canvas.create_line(*points, fill=foreground, width=2, capstyle="round",
                           joinstyle="round")

    def box(x1, y1, x2, y2):
        canvas.create_rectangle(x1, y1, x2, y2, outline=foreground, width=2)

    if kind == "File Organizer":
        line(7, 15, 7, 11, 16, 11, 19, 15, 32, 15, 32, 29, 7, 29, 7, 15, 19, 15)
    elif kind == "Client File Prep":
        line(11, 8, 23, 8, 29, 14, 29, 31, 11, 31, 11, 8)
        line(23, 8, 23, 14, 29, 14)
        line(15, 22, 18, 25, 25, 18)
    elif kind == "Split Dataset":
        box(7, 8, 17, 16)
        box(23, 8, 33, 16)
        box(7, 24, 17, 32)
        box(23, 24, 33, 32)
    elif kind == "Merge Datasets":
        box(7, 9, 17, 17)
        box(23, 9, 33, 17)
        line(12, 17, 12, 21, 20, 25, 28, 21, 28, 17)
        line(20, 25, 20, 32)
    else:
        line(8, 12, 30, 12, 26, 8)
        line(30, 12, 26, 16)
        line(32, 27, 10, 27, 14, 23)
        line(10, 27, 14, 31)
    return canvas
