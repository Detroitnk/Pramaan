"""Unit tests for the event bus."""

from __future__ import annotations

from app.services.event_bus import EventBus


def test_subscribe_and_emit():
    bus = EventBus()
    received = []
    bus.subscribe("x", received.append)
    bus.emit("x", 42)
    assert received == [42]


def test_emit_async_uses_dispatch():
    calls = []
    bus = EventBus(ui_dispatch=lambda f: calls.append(f))
    bus.subscribe("x", lambda d: None)
    bus.emit_async("x", 1)
    # emit_async should route through the injected dispatcher, not run inline.
    assert len(calls) == 1


def test_unsubscribe():
    bus = EventBus()
    received = []
    sub = bus.subscribe("x", received.append)
    bus.unsubscribe(sub)
    bus.emit("x", 1)
    assert received == []


def test_handler_exception_is_isolated():
    bus = EventBus()
    received = []

    def bad(_):
        raise ValueError("boom")

    bus.subscribe("x", bad)
    bus.subscribe("x", received.append)
    bus.emit("x", 7)  # must not raise
    assert received == [7]
