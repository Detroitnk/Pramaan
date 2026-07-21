"""Internal event bus.

The event bus is the sole channel by which background threads communicate with
the UI. Workers call :meth:`EventBus.emit_async`; the bus marshals each handler
onto the UI thread via a framework-supplied dispatch function, so handlers only
ever run where it is safe to touch widgets (see
``.ai-docs/THREADING_MODEL.md`` -- Event Bus Thread Marshaling).

Decoupling the bus from any specific UI framework (the dispatcher is injected)
keeps services testable: a test can supply a synchronous dispatcher and drive
the whole scan pipeline without a GUI.
"""

from __future__ import annotations

import logging
import threading
import uuid
from typing import Any, Callable

logger = logging.getLogger(__name__)

#: A UI-dispatch function schedules a zero-arg callable to run on the UI thread.
UIDispatch = Callable[[Callable[[], None]], None]

#: An event handler receives the event payload.
Handler = Callable[[Any], None]


def _direct_dispatch(func: Callable[[], None]) -> None:
    """Default dispatcher: run immediately on the calling thread.

    Used in tests and headless contexts. In the GUI this is replaced by a
    dispatcher that posts onto the Qt event loop.
    """
    func()


class EventBus:
    """Thread-safe publish/subscribe hub with UI-thread marshaling.

    Thread Safety:
        Subscription bookkeeping is guarded by a lock. :meth:`emit_async` may be
        called from any thread; handlers are dispatched via the injected
        ``ui_dispatch`` so they execute on the UI thread.
    """

    def __init__(self, ui_dispatch: UIDispatch | None = None) -> None:
        """Create an event bus.

        Args:
            ui_dispatch: Callable that runs a zero-arg function on the UI thread.
                Defaults to direct (synchronous) dispatch for tests/headless use.
        """
        self._ui_dispatch: UIDispatch = ui_dispatch or _direct_dispatch
        self._lock = threading.Lock()
        # event_type -> {subscription_id: handler}
        self._subscribers: dict[str, dict[str, Handler]] = {}

    def set_ui_dispatch(self, ui_dispatch: UIDispatch) -> None:
        """Install the real UI dispatcher (called once the event loop exists)."""
        with self._lock:
            self._ui_dispatch = ui_dispatch

    def subscribe(self, event_type: str, handler: Handler) -> str:
        """Subscribe ``handler`` to ``event_type``.

        Returns:
            A subscription id that can be passed to :meth:`unsubscribe`.
        """
        subscription_id = uuid.uuid4().hex
        with self._lock:
            self._subscribers.setdefault(event_type, {})[subscription_id] = handler
        return subscription_id

    def unsubscribe(self, subscription_id: str) -> None:
        """Remove a subscription by id. Silently ignores unknown ids."""
        with self._lock:
            for handlers in self._subscribers.values():
                if subscription_id in handlers:
                    del handlers[subscription_id]
                    return

    def emit(self, event_type: str, data: Any = None) -> None:
        """Emit synchronously on the current thread.

        Only safe to call from the UI thread. Background code must use
        :meth:`emit_async`.
        """
        for handler in self._handlers_for(event_type):
            self._safe_call(handler, data)

    def emit_async(self, event_type: str, data: Any = None) -> None:
        """Emit from any thread; handlers run on the UI thread."""
        for handler in self._handlers_for(event_type):
            # Bind handler and data as defaults to avoid late-binding in the loop.
            self._ui_dispatch(
                lambda h=handler, d=data: self._safe_call(h, d)
            )

    # -- internals ------------------------------------------------------------
    def _handlers_for(self, event_type: str) -> list[Handler]:
        with self._lock:
            return list(self._subscribers.get(event_type, {}).values())

    @staticmethod
    def _safe_call(handler: Handler, data: Any) -> None:
        """Invoke a handler, logging (never raising) on failure.

        A misbehaving subscriber must never crash a worker thread or the event
        loop.
        """
        try:
            handler(data)
        except Exception:  # noqa: BLE001 - boundary: log and continue
            logger.exception("Event handler raised an exception")
