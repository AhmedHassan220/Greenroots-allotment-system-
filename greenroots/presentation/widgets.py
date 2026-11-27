"""Reusable Tkinter widgets shared by every screen (DRY).

* ``DataTable``  - a scrollable ``ttk.Treeview`` used for every list of records.
* ``Field`` and ``FormDialog`` - a modal form built from a list of field definitions.
* ``TextDialog`` - a read-only window for receipts, breakdowns and summaries.
* ``toolbar`` - a row of buttons.

Combobox entries always start with the record's ID (e.g. ``"H-0001  Amira Khan"``),
so ``id_from_choice`` can recover the ID without searching by name. Options that are
not records are written in brackets, e.g. ``"(none)"`` or ``"(all sites)"``.
"""

import tkinter as tk
from tkinter import messagebox, ttk

from greenroots.common.errors import GreenRootsError, ValidationError

PAD = 6
NONE_CHOICE = "(none)"


# ------------------------------------------------------------------ helpers
def choice(item_id: str, text: str) -> str:
    """Text for a combobox entry. The ID always comes first."""
    return f"{item_id}  {text}"


def id_from_choice(value) -> str:
    """Return the ID at the start of a combobox entry.

    Entries in brackets, such as '(none)' or '(all sites)', are options rather than
    records, so they give '' (fix for defect DEF-04: 'All sites' was read as site 'All').
    """
    text = str(value or "").strip()
    if not text or text.startswith("("):
        return ""
    return text.split()[0]


def chosen_id(value, what: str) -> str:
    """Like ``id_from_choice`` but raises a ValidationError when nothing is chosen."""
    item_id = id_from_choice(value)
    if not item_id:
        raise ValidationError(f"Please choose {what}.")
    return item_id


def toolbar(parent, buttons) -> ttk.Frame:
    """A row of buttons. ``buttons`` is a list of (text, command) pairs."""
    bar = ttk.Frame(parent)
    for text, command in buttons:
        ttk.Button(bar, text=text, command=command).pack(side="left", padx=(0, PAD))
    return bar


# ---------------------------------------------------------------- DataTable
class DataTable(ttk.Frame):
    """A scrollable table. Each row's Treeview ``iid`` is the record's ID."""

    def __init__(self, parent, columns, height: int = 10, on_select=None, on_double_click=None) -> None:
        """``columns`` is a list of (key, heading, width) or (key, heading, width, anchor) tuples."""
        super().__init__(parent)
        keys = [column[0] for column in columns]
        self.tree = ttk.Treeview(self, columns=keys, show="headings", height=height, selectmode="browse")
        for key, heading, width, *anchor in columns:
            self.tree.heading(key, text=heading, anchor=anchor[0] if anchor else "w")
            self.tree.column(key, width=width, minwidth=40, anchor=anchor[0] if anchor else "w", stretch=True)
        scroll = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scroll.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.tree.tag_configure("odd", background="#f3f7f3")
        if on_select is not None:
            self.tree.bind("<<TreeviewSelect>>", lambda _event: on_select())
        if on_double_click is not None:
            self.tree.bind("<Double-1>", lambda _event: on_double_click())

    def load(self, rows) -> None:
        """Replace the rows. ``rows`` is a list of (row_id, values) pairs; the selection is kept if possible."""
        selected = self.selected_id()
        self.tree.delete(*self.tree.get_children())
        for index, (row_id, values) in enumerate(rows):
            self.tree.insert("", "end", iid=row_id, values=[str(v) for v in values],
                             tags=("odd",) if index % 2 else ())
        if selected and self.tree.exists(selected):
            self.select(selected)

    def select(self, row_id: str) -> None:
        if self.tree.exists(row_id):
            self.tree.selection_set(row_id)
            self.tree.focus(row_id)
            self.tree.see(row_id)

    def selected_id(self) -> str:
        selection = self.tree.selection()
        return selection[0] if selection else ""

    def row_ids(self) -> list[str]:
        return list(self.tree.get_children())

    def row_values(self, row_id: str) -> list[str]:
        return [str(value) for value in self.tree.item(row_id, "values")]


# --------------------------------------------------------------- FormDialog
class Field:
    """Definition of one input in a ``FormDialog``.

    kind: ``"entry"`` (one line), ``"combo"`` (choose from ``values``),
    ``"text"`` (several lines) or ``"label"`` (read-only information).
    """

    def __init__(self, name: str, label: str, kind: str = "entry", values=(), initial="", hint: str = "",
                 width: int = 42) -> None:
        if kind not in ("entry", "combo", "text", "label"):
            raise ValueError(f"Unknown field kind: {kind}")
        self.name = name
        self.label = label
        self.kind = kind
        self.values = list(values)
        self.initial = "" if initial is None else str(initial)
        self.hint = hint
        self.width = width


class FormDialog(tk.Toplevel):
    """A modal form.

    ``on_submit(values)`` performs the action through the facade. If it raises a
    ``GreenRootsError`` the message is shown and the form stays open, so the user
    can correct the input without typing everything again (NFR-01, NFR-02).
    ``on_success(result)`` runs after the form has closed.
    """

    def __init__(self, parent, title: str, fields, on_submit, on_success=None, submit_text: str = "Save") -> None:
        super().__init__(parent)
        self.title(title)
        self.transient(parent.winfo_toplevel())
        self.resizable(False, False)
        self.result = None
        self.succeeded = False
        self._on_submit = on_submit
        self._on_success = on_success
        self._getters = {}
        self._setters = {}

        body = ttk.Frame(self, padding=12)
        body.grid(row=0, column=0, sticky="nsew")
        first_input = None
        for row, field in enumerate(fields):
            ttk.Label(body, text=field.label).grid(row=row * 2, column=0, sticky="nw", padx=(0, PAD), pady=(PAD, 0))
            widget = self._make_input(body, field)
            widget.grid(row=row * 2, column=1, sticky="we", pady=(PAD, 0))
            if field.hint:
                ttk.Label(body, text=field.hint, style="Hint.TLabel").grid(row=row * 2 + 1, column=1, sticky="w")
            if first_input is None and field.kind != "label":
                first_input = widget

        buttons = ttk.Frame(body)
        buttons.grid(row=len(fields) * 2, column=0, columnspan=2, sticky="e", pady=(12, 0))
        ttk.Button(buttons, text="Cancel", command=self.destroy).pack(side="right")
        ttk.Button(buttons, text=submit_text, style="Accent.TButton",
                   command=self.submit).pack(side="right", padx=(0, PAD))

        self.bind("<Escape>", lambda _event: self.destroy())
        if first_input is not None:
            first_input.focus_set()

    def _make_input(self, parent, field: Field):
        if field.kind == "label":
            widget = ttk.Label(parent, text=field.initial, wraplength=360, style="Info.TLabel")
            self._getters[field.name] = lambda: field.initial
            self._setters[field.name] = lambda value: widget.configure(text=str(value))
            return widget
        if field.kind == "text":
            widget = tk.Text(parent, width=field.width, height=5, wrap="word", font="TkDefaultFont",
                             relief="solid", borderwidth=1)
            widget.insert("1.0", field.initial)
            self._getters[field.name] = lambda: widget.get("1.0", "end-1c")

            def set_text(value) -> None:
                widget.delete("1.0", "end")
                widget.insert("1.0", str(value))
            self._setters[field.name] = set_text
            return widget
        variable = tk.StringVar(self, value=field.initial)
        if field.kind == "combo":
            widget = ttk.Combobox(parent, textvariable=variable, values=field.values, state="readonly",
                                  width=field.width - 3)
        else:
            widget = ttk.Entry(parent, textvariable=variable, width=field.width)
            widget.bind("<Return>", lambda _event: self.submit())
        self._getters[field.name] = variable.get
        self._setters[field.name] = variable.set
        return widget

    def values(self) -> dict:
        return {name: getter() for name, getter in self._getters.items()}

    def set_value(self, name: str, value) -> None:
        self._setters[name](value)

    def show(self) -> "FormDialog":
        """Make the form modal and wait until it is closed."""
        try:
            self.grab_set()
        except tk.TclError:  # the window manager may refuse a grab; the form still works
            pass
        self.wait_window()
        return self

    def submit(self) -> None:
        try:
            result = self._on_submit(self.values())
        except GreenRootsError as error:
            messagebox.showerror("Please check the details", str(error), parent=self)
            return
        self.result = result
        self.succeeded = True
        self.destroy()
        if self._on_success is not None:
            self._on_success(result)


# --------------------------------------------------------------- TextDialog
class TextDialog(tk.Toplevel):
    """A read-only text window (receipts, charge breakdowns, holder details)."""

    def __init__(self, parent, title: str, text: str, width: int = 64, height: int = 26) -> None:
        super().__init__(parent)
        self.title(title)
        self.transient(parent.winfo_toplevel())
        frame = ttk.Frame(self, padding=12)
        frame.pack(fill="both", expand=True)
        self.text = tk.Text(frame, width=width, height=height, wrap="word", font="TkFixedFont",
                            relief="solid", borderwidth=1, padx=8, pady=8)
        scroll = ttk.Scrollbar(frame, orient="vertical", command=self.text.yview)
        self.text.configure(yscrollcommand=scroll.set)
        self.text.insert("1.0", text)
        self.text.configure(state="disabled")
        self.text.grid(row=0, column=0, sticky="nsew")
        scroll.grid(row=0, column=1, sticky="ns")
        frame.columnconfigure(0, weight=1)
        frame.rowconfigure(0, weight=1)
        buttons = ttk.Frame(frame)
        buttons.grid(row=1, column=0, columnspan=2, sticky="e", pady=(PAD * 2, 0))
        ttk.Button(buttons, text="Close", command=self.destroy).pack(side="right")
        ttk.Button(buttons, text="Copy text", command=self.copy).pack(side="right", padx=(0, PAD))
        self.bind("<Escape>", lambda _event: self.destroy())

    def content(self) -> str:
        return self.text.get("1.0", "end-1c")

    def copy(self) -> None:
        self.clipboard_clear()
        self.clipboard_append(self.content())
