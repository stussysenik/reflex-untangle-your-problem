"""Session identity: a vivid accent color and signal-driven motion params.

Ports the Fibonacci color generator and the motion mapping from the React app.
Server-side, so the cross-session contrast history (localStorage) is replaced by
a per-generation random seed — the fib palette guarantees a saturated color.
"""

from __future__ import annotations

import random
from dataclasses import dataclass

from .schema import Signals


def _fib(n: int) -> int:
    if n <= 1:
        return n
    a, b = 0, 1
    for _ in range(2, n + 1):
        a, b = b, a + b
    return b


def _fib_color(seed: int) -> str:
    off = seed * 7
    r = min(255, int((_fib((off + 5) % 20) * 15 % 256) * 1.5))
    g = min(255, int((_fib((off + 11) % 20) * 13 % 256) * 1.5))
    b = min(255, int((_fib((off + 17) % 20) * 11 % 256) * 1.5))
    return f"rgb({r}, {g}, {b})"


def session_color() -> str:
    """A saturated accent color for the itinerary header, fresh each run."""
    return _fib_color(random.randint(0, 99))


@dataclass
class Motion:
    """Reveal choreography, tuned by the reader's inferred energy and mood."""

    duration_scale: float = 1.0
    easing: str = "cubic-bezier(0.22, 1, 0.36, 1)"
    reveal_distance: int = 24


def signals_to_motion(signals: Signals | None) -> Motion:
    """Energy sets the pace; anxiety gentles it. Mirrors src/creative/motion.ts."""
    if signals is None:
        return Motion()

    m = Motion()
    if signals.energy == "high":
        m.duration_scale = 0.7
        m.easing = "cubic-bezier(0.34, 1.56, 0.64, 1)"  # spring-like
        m.reveal_distance = 32
    elif signals.energy == "low":
        m.duration_scale = 1.4
        m.easing = "cubic-bezier(0.4, 0, 0.2, 1)"  # smooth
        m.reveal_distance = 16

    if signals.mood in ("anxious", "overwhelmed"):
        m.duration_scale *= 1.2
        m.reveal_distance = max(8, m.reveal_distance - 8)

    return m
