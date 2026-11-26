"""Observer pattern: the subject keeps a list of observers and notifies them of changes."""


class Observable:
    """Subject in the Observer pattern.

    An observer is either an object with an ``update(event)`` method (e.g. a
    Tkinter view) or a plain function taking the event name. The subject does
    not know the observers' concrete classes (loose coupling).
    """

    def __init__(self) -> None:
        self._observers: list = []

    def subscribe(self, observer) -> None:
        if not (callable(observer) or callable(getattr(observer, "update", None))):
            raise TypeError("An observer must be callable or have an update(event) method.")
        if observer not in self._observers:
            self._observers.append(observer)

    def unsubscribe(self, observer) -> None:
        if observer in self._observers:
            self._observers.remove(observer)

    def notify(self, event: str) -> None:
        for observer in list(self._observers):  # copy: an observer may unsubscribe while being notified
            handler = getattr(observer, "update", None)
            if callable(handler):
                handler(event)
            else:
                observer(event)

    @property
    def observer_count(self) -> int:
        return len(self._observers)
