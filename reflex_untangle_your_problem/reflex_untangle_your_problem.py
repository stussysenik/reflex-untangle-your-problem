"""Untangle Your Problem — a pure-Python Reflex port of the React/Temporal app.

A folding-paper deck (one action per sheet) that turns a brain dump into a traced,
actionable itinerary via NVIDIA NIM. UI is a pure function of `State`.
"""

from __future__ import annotations

import reflex as rx

from . import components as c
from .state import State

STAGE_CLASS = "untangle-stage font-sans bg-white text-black selection:bg-insight selection:text-black"


def _fold_label(panel: str) -> rx.Component:
    return rx.match(
        panel,
        ("brief", rx.fragment("Brief")),
        ("compose", rx.fragment("Compose")),
        ("itinerary", rx.fragment("Itinerary")),
        ("source", rx.fragment("Source")),
        rx.fragment(panel),
    )


def _fold_nav() -> rx.Component:
    """Fold controls — only shown when a phase has more than one sheet."""
    return rx.el.nav(
        rx.el.button(
            "←",
            on_click=State.prev_fold,
            disabled=State.current_fold == 0,
            custom_attrs={"aria-label": "Previous sheet"},
        ),
        rx.el.span(
            rx.foreach(
                State.deck,
                lambda p, i: rx.el.span(
                    _fold_label(p),
                    rx.cond(
                        i < State.deck_len - 1,
                        rx.el.span(" / ", class_name="fold-nav__sep"),
                        rx.fragment(),
                    ),
                    class_name=rx.cond(i == State.current_fold, "fold-nav__active", "fold-nav__dim"),
                ),
            ),
        ),
        rx.el.button(
            "→",
            on_click=State.next_fold,
            disabled=State.current_fold == State.deck_len - 1,
            custom_attrs={"aria-label": "Next sheet"},
        ),
        class_name="fold-nav no-print",
        custom_attrs={"aria-label": "Fold between sheets"},
    )


def _stage_view() -> rx.Component:
    """Single-sheet phases: brief/compose, working, error."""
    return rx.el.div(
        rx.el.section(
            rx.el.div(
                rx.match(
                    State.panel,
                    ("brief", c.render_brief()),
                    ("compose", c.render_compose()),
                    ("working", c.render_working()),
                    ("error", c.render_error()),
                    ("history", c.render_history()),
                    c.render_brief(),
                ),
                key=State.panel,
                tab_index=-1,
                class_name="paper__sheet paper__sheet--folding",
            ),
            class_name="paper",
            custom_attrs={"aria-roledescription": "Sheet", "aria-label": State.panel_label},
        ),
        rx.cond(State.deck_len > 1, _fold_nav(), rx.fragment()),
        class_name=STAGE_CLASS,
    )


def _duo_view() -> rx.Component:
    """Success: itinerary + source trace, side by side (stacked on narrow screens)."""
    return rx.el.div(
        rx.el.section(
            rx.el.div(
                c.render_itinerary(),
                tab_index=-1,
                class_name="duo__pane duo__pane--enter",
                custom_attrs={"aria-label": "Itinerary"},
            ),
            rx.el.div(
                c.render_source(),
                class_name="duo__pane duo__pane--enter",
                custom_attrs={"aria-label": "Source trace"},
            ),
            class_name="duo",
            custom_attrs={"aria-label": "Your untangled result — itinerary and source trace"},
        ),
        class_name=STAGE_CLASS,
    )


def index() -> rx.Component:
    return rx.cond(State.phase == "success", _duo_view(), _stage_view())


app = rx.App(
    stylesheets=["/untangle.css"],
    style={"font_family": "'Helvetica Neue', Helvetica, Arial, sans-serif"},
)
app.add_page(index, title="Untangle your problem 🍝")
