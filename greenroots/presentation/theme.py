"""Colours and styles of the Tkinter interface, kept in one place.

Black header and status bar, beige background, zinc greys for tabs and table headings,
light blue action buttons (navy text) and green for the selected tab and confirm buttons.
The 'clam' ttk theme is used because it works the same on Windows, macOS and Linux.
"""

import tkinter as tk
from tkinter import font as tkfont
from tkinter import ttk

BLACK = "#121212"
BEIGE = "#f5efe0"
BEIGE_LIGHT = "#fbf8f1"
BEIGE_DARK = "#e2d6bc"
ZINC_100 = "#f4f4f5"
ZINC_200 = "#e4e4e7"
ZINC_300 = "#d4d4d8"
ZINC_400 = "#a1a1aa"
ZINC_600 = "#52525b"
ZINC_700 = "#3f3f46"
ZINC_800 = "#27272a"
LIGHT_BLUE = "#bfdbfe"
LIGHT_BLUE_HOVER = "#93c5fd"
BLUE = "#3b82f6"            # focus outline of input fields
NAVY = "#1e3a8a"            # text on light blue
GREEN = "#2e7d32"
GREEN_DARK = "#1b5e20"
WHITE = "#ffffff"

STRIPE = BEIGE_LIGHT        # background of every second table row


def apply_theme(root: tk.Misc) -> None:
    """Configure every ttk style used by the application."""
    style = ttk.Style(root)
    if "clam" in style.theme_names():
        style.theme_use("clam")
    family = tkfont.nametofont("TkDefaultFont").actual("family")
    normal, bold = (family, 10), (family, 10, "bold")
    root.configure(background=BEIGE)

    # ------------------------------------------------------------- defaults
    style.configure(".", font=normal, background=BEIGE, foreground=ZINC_800, bordercolor=BEIGE_DARK,
                    lightcolor=BEIGE, darkcolor=BEIGE_DARK, troughcolor=BEIGE_LIGHT, focuscolor=BLUE,
                    selectbackground=LIGHT_BLUE, selectforeground=NAVY)

    # --------------------------------------------------------------- header
    style.configure("Header.TFrame", background=BLACK)
    style.configure("HeaderStripe.TFrame", background=GREEN)
    style.configure("Header.TLabel", background=BLACK, foreground=BEIGE, font=(family, 18, "bold"))
    style.configure("SubHeader.TLabel", background=BLACK, foreground=ZINC_400, font=(family, 10))
    style.configure("Status.TLabel", background=BLACK, foreground=BEIGE, padding=(12, 5))

    # --------------------------------------------------------------- labels
    style.configure("Caption.TLabel", foreground=ZINC_600, padding=(0, 0, 0, 4))
    style.configure("Hint.TLabel", foreground=ZINC_600, font=(family, 9))
    style.configure("Info.TLabel", foreground=GREEN_DARK)
    style.configure("Section.TLabel", font=(family, 11, "bold"), foreground=GREEN_DARK)
    style.configure("TLabelframe", background=BEIGE, bordercolor=BEIGE_DARK)
    style.configure("TLabelframe.Label", background=BEIGE, foreground=GREEN_DARK, font=bold)

    # ------------------------------------------------------------ KPI cards
    style.configure("Card.TFrame", background=BEIGE_LIGHT, relief="solid", borderwidth=1, bordercolor=BEIGE_DARK)
    style.configure("CardTitle.TLabel", background=BEIGE_LIGHT, foreground=ZINC_600, font=(family, 9))
    style.configure("CardValue.TLabel", background=BEIGE_LIGHT, foreground=GREEN_DARK, font=(family, 16, "bold"))

    # ----------------------------------------------------------------- tabs
    style.configure("TNotebook", background=BEIGE, bordercolor=BEIGE_DARK, tabmargins=(2, 4, 2, 0))
    style.configure("TNotebook.Tab", background=ZINC_200, foreground=ZINC_800, padding=(14, 6),
                    bordercolor=ZINC_300, lightcolor=ZINC_200, font=normal)
    style.map("TNotebook.Tab",
              background=[("selected", GREEN), ("active", ZINC_300)],
              foreground=[("selected", WHITE)],
              lightcolor=[("selected", GREEN)],
              font=[("selected", bold)])

    # -------------------------------------------------------------- buttons
    _flat_button(style, "TButton", LIGHT_BLUE, LIGHT_BLUE_HOVER, bold, NAVY)   # action buttons
    _flat_button(style, "Accent.TButton", GREEN, GREEN_DARK, bold)             # confirm: Save, Allocate...
    _flat_button(style, "Secondary.TButton", ZINC_700, ZINC_800, normal)       # Cancel, Close, Clear

    # ------------------------------------------------------- inputs & check
    style.configure("TEntry", fieldbackground=WHITE, bordercolor=ZINC_300, lightcolor=WHITE, padding=4)
    style.map("TEntry", bordercolor=[("focus", BLUE)], lightcolor=[("focus", BLUE)])
    # all comboboxes are read-only lists, so their text is never shown as "selected" (white on white)
    style.configure("TCombobox", fieldbackground=WHITE, background=ZINC_200, bordercolor=ZINC_300,
                    arrowcolor=ZINC_800, foreground=ZINC_800, selectbackground=WHITE, selectforeground=ZINC_800,
                    padding=3)
    style.map("TCombobox", fieldbackground=[("readonly", WHITE)], selectbackground=[("readonly", WHITE)],
              selectforeground=[("readonly", ZINC_800)], foreground=[("readonly", ZINC_800)],
              bordercolor=[("focus", BLUE)])
    root.option_add("*TCombobox*Listbox.selectBackground", LIGHT_BLUE)
    root.option_add("*TCombobox*Listbox.selectForeground", NAVY)
    style.configure("TCheckbutton", background=BEIGE, foreground=ZINC_800, indicatorbackground=WHITE)
    style.map("TCheckbutton", background=[("active", BEIGE)], indicatorbackground=[("selected", GREEN)])
    style.configure("Vertical.TScrollbar", background=ZINC_300, troughcolor=BEIGE_LIGHT, bordercolor=BEIGE_DARK,
                    arrowcolor=ZINC_700, lightcolor=ZINC_300, darkcolor=ZINC_300)

    # --------------------------------------------------------------- tables
    style.configure("Treeview", background=WHITE, fieldbackground=WHITE, foreground=ZINC_800, rowheight=26,
                    bordercolor=BEIGE_DARK)
    style.map("Treeview", background=[("selected", LIGHT_BLUE)], foreground=[("selected", NAVY)])
    style.configure("Treeview.Heading", background=ZINC_800, foreground=BEIGE, font=bold, relief="flat",
                    bordercolor=ZINC_700, lightcolor=ZINC_800, darkcolor=ZINC_800, padding=(6, 5))
    style.map("Treeview.Heading", background=[("active", ZINC_700)], foreground=[("active", WHITE)])


def _flat_button(style: ttk.Style, name: str, colour: str, hover: str, font, text: str = WHITE) -> None:
    """A flat, filled button that turns a deeper shade when the mouse is over it."""
    style.configure(name, background=colour, foreground=text, bordercolor=colour, lightcolor=colour,
                    darkcolor=colour, focuscolor=colour, relief="flat", padding=(14, 6), font=font)
    style.map(name,
              background=[("disabled", ZINC_300), ("pressed", hover), ("active", hover)],
              bordercolor=[("pressed", hover), ("active", hover)],
              lightcolor=[("pressed", hover), ("active", hover)],
              darkcolor=[("pressed", hover), ("active", hover)],
              foreground=[("disabled", ZINC_600)])
