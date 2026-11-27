"""Abstract base class for every screen of the Tkinter interface."""

from abc import ABC, abstractmethod
from tkinter import messagebox, ttk

from greenroots.common.errors import GreenRootsError
from greenroots.presentation.widgets import FormDialog, TextDialog

APP_NAME = "GreenRoots"


class BaseView(ABC):
    """One tab of the main window.

    * **Template Method:** the constructor fixes the steps - create the frame,
      call the abstract ``build()`` hook, subscribe to the facade, then call the
      abstract ``refresh()`` hook. Subclasses only fill in the two hooks.
    * **Observer:** the view subscribes to the facade. ``update(event)`` refreshes
      the view when an event listed in ``events`` arrives, so screens never poll.
    * The view *wraps* a ``ttk.Frame`` instead of inheriting from it, because Tk
      widgets already have an ``update()`` method that the Observer's
      ``update(event)`` would hide (composition over inheritance).

    Views only call the facade. They contain no business rules: every rule is
    checked in the business layer and reported here as a ``GreenRootsError``.
    """

    key = "view"                    # name used by MainWindow.show_view()
    title = "View"                  # text on the tab
    events: tuple[str, ...] = ()    # facade events that make this view refresh

    def __init__(self, parent, facade) -> None:
        self.facade = facade
        self.frame = ttk.Frame(parent, padding=8)
        self.build()
        self.facade.subscribe(self)
        self.frame.bind("<Destroy>", self._on_destroy, add="+")
        self.refresh()

    # ------------------------------------------------------------ hooks
    @abstractmethod
    def build(self) -> None:
        """Create the widgets of the view."""

    @abstractmethod
    def refresh(self) -> None:
        """Reload the data shown by the view from the facade."""

    # ---------------------------------------------------------- observer
    def update(self, event: str) -> None:
        """Called by the facade (Observer pattern) after data has changed."""
        if event in self.events:
            self.refresh()

    def _on_destroy(self, event) -> None:
        if event.widget is self.frame:
            self.facade.unsubscribe(self)

    # ---------------------------------------------------------- messages
    def show_error(self, message: str) -> None:
        messagebox.showerror(APP_NAME, message, parent=self.frame)

    def show_info(self, message: str) -> None:
        messagebox.showinfo(APP_NAME, message, parent=self.frame)

    def confirm(self, message: str) -> bool:
        return messagebox.askyesno("Please confirm", message, parent=self.frame)

    def show_text(self, title: str, text: str) -> TextDialog:
        return TextDialog(self.frame, title, text)

    # ----------------------------------------------------------- actions
    def run_action(self, action, *args, success: str | None = None):
        """Call the facade and show any business error as a message (NFR-02: never crash).

        Returns the facade's result, or None if the action was refused.
        """
        try:
            result = action(*args)
        except GreenRootsError as error:
            self.show_error(str(error))
            return None
        if success:
            self.show_info(success)
        return result

    def open_form(self, title: str, fields, on_submit, on_success=None, submit_text: str = "Save") -> FormDialog:
        """Open a modal form; see ``FormDialog`` for how errors are handled."""
        dialog = FormDialog(self.frame, title, fields, on_submit, on_success, submit_text)
        return dialog.show()

    def selected(self, table, what: str) -> str:
        """The ID of the selected row, or '' after asking the user to select one."""
        row_id = table.selected_id()
        if not row_id:
            self.show_info(f"Please select {what} first.")
        return row_id
