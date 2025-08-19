from collections import defaultdict
from typing import Callable, Any

class EventBus:
    def __init__(self):
        self._subs = defaultdict(list)

    def subscribe(self, name: str, fn: Callable[..., Any]):
        self._subs[name].append(fn)
        return (name, fn)

    def unsubscribe(self, sub):
        name, fn = sub
        if fn in self._subs[name]:
            self._subs[name].remove(fn)

    def emit(self, name: str, **payload):
        for fn in list(self._subs[name]):
            try:
                fn(**payload)
            except Exception as e:
                print(f"[EventBus] handler error in '{name}': {e}")
