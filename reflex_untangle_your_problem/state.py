"""Application state — the finite phases of untangling, plus the background
handler that drives a synthetic Temporal-style event stream around the NIM call.

UI is a pure function of this state (`UI = f(state)`): components read the
computed vars below and dispatch intents; all side effects live in `deconstruct`.
"""

from __future__ import annotations

import asyncio
import json
import random
import re
import time
from dataclasses import dataclass

import reflex as rx
from reflex.event import KeyInputInfo

from .creative import session_color
from .generate import untangle

MAX_WORDS = 650

# One sheet of the folding-paper deck. Each phase maps to a deck of sheets.
PANEL_LABEL = {
    "brief": "Brief",
    "compose": "Compose",
    "working": "Working",
    "itinerary": "Itinerary",
    "source": "Source",
    "error": "Error",
    "history": "History",
}


@dataclass
class Item:
    """One actionable task, UI-shaped (snake_case, with a stable id)."""

    id: str = ""
    dish_name: str = ""
    quantity: str = ""
    source_trigger: str = ""
    expert_advice: str = ""


@dataclass
class EventRow:
    """A single line in the Workflow History panel."""

    event_id: int = 0
    event_type: str = ""
    elapsed_ms: int = 0
    detail: str = ""


@dataclass
class Chunk:
    """A span of the original brain dump, optionally traced to a menu item."""

    text: str = ""
    kind: str = "normal"  # "normal" | "highlight"
    item_index: int = 0
    item_id: str = ""


@dataclass
class HistoryEntry:
    """A record in the historical log of deconstruction runs."""

    id: int = 0
    timestamp_str: str = ""
    session_id: str = ""
    preview: str = ""


def _find_trigger(haystack: str, needle: str) -> tuple[int, int] | None:
    """Locate a verbatim trigger, tolerating whitespace the model normalized."""
    exact = haystack.find(needle)
    if exact != -1:
        return (exact, exact + len(needle))
    pattern = re.sub(r"\s+", r"\\s+", re.escape(needle))
    m = re.search(pattern, haystack)
    return (m.start(), m.end()) if m else None


def _session_id() -> str:
    return f"BATCH-0x{random.randint(0, 0xFFFF):04X}"


# Synthetic workflow beats emitted while the NIM request is in flight — (at_seconds,
# event_type, detail, animation_beat). Keeps the loading scene alive and honest.
_SYNTHETIC_EVENTS = [
    (1.2, "Activity Task Scheduled", "activity: untangleActivity", "structuring"),
    (2.4, "Activity Task Started", "worker: nim-worker", "personalizing"),
]


class State(rx.State):
    """The app state machine: idle → starting → loading → success | error."""

    brain_dump: str = ""
    phase: str = "idle"  # idle | loading | success | error
    workflow_id: str = ""
    elapsed: int = 0
    session_id: str = ""
    header_color: str = "#000000"
    error: str = ""
    active_item_id: str = ""
    fold: int = 0

    items: list[Item] = []
    mood: str = ""
    energy: str = ""
    domain: str = ""
    language: str = ""

    events: list[EventRow] = []
    beat: str = ""  # analyzing | structuring | personalizing | done

    history_list: list[HistoryEntry] = []

    # -------------------------------------------------------------- derived ---

    @rx.var
    def word_count(self) -> int:
        return len([w for w in self.brain_dump.strip().split() if w])

    @rx.var
    def is_input_valid(self) -> bool:
        return 0 < self.word_count <= MAX_WORDS

    @rx.var
    def over_limit(self) -> bool:
        return self.word_count > MAX_WORDS

    @rx.var
    def is_busy(self) -> bool:
        return self.phase == "loading"

    @rx.var
    def deck(self) -> list[str]:
        if self.phase == "success":
            return ["itinerary", "source"]
        if self.phase == "loading":
            return ["working"]
        if self.phase == "error":
            return ["error"]
        if self.phase == "history":
            return ["history"]
        return ["brief", "compose"]

    @rx.var
    def deck_len(self) -> int:
        return len(self.deck)

    @rx.var
    def current_fold(self) -> int:
        return min(self.fold, self.deck_len - 1)

    @rx.var
    def panel(self) -> str:
        return self.deck[self.current_fold]

    @rx.var
    def panel_label(self) -> str:
        return PANEL_LABEL[self.panel]

    @rx.var
    def item_count(self) -> int:
        return len(self.items)

    @rx.var
    def things_word(self) -> str:
        return "thing" if self.item_count == 1 else "things"

    @rx.var
    def event_count(self) -> int:
        return len(self.events)

    @rx.var
    def status_label(self) -> str:
        return "RUNNING" if self.phase == "loading" else "STARTING"

    @rx.var
    def text_chunks(self) -> list[Chunk]:
        """Map each menu item back to its verbatim trigger in the input."""
        text = self.brain_dump
        if not text or not self.items:
            return [Chunk(text=text, kind="normal")]

        matches: list[tuple[int, int, int, str]] = []
        for idx, item in enumerate(self.items):
            found = _find_trigger(text, item.source_trigger)
            if found:
                matches.append((found[0], found[1], idx + 1, item.id))
        matches.sort(key=lambda m: m[0])

        unique: list[tuple[int, int, int, str]] = []
        last = 0
        for m in matches:
            if m[0] >= last:
                unique.append(m)
                last = m[1]

        chunks: list[Chunk] = []
        cursor = 0
        for start, end, index, item_id in unique:
            if start > cursor:
                chunks.append(Chunk(text=text[cursor:start], kind="normal"))
            chunks.append(
                Chunk(text=text[start:end], kind="highlight", item_index=index, item_id=item_id)
            )
            cursor = end
        if cursor < len(text):
            chunks.append(Chunk(text=text[cursor:], kind="normal"))
        return chunks

    # --------------------------------------------------------------- intents ---

    @rx.event
    def set_brain_dump(self, value: str):
        self.brain_dump = value

    @rx.event
    def goto_compose(self):
        self.fold = 1

    @rx.event
    def go_to_edit(self):
        self.phase = "idle"
        self.fold = 1

    @rx.event
    def view_results(self):
        if self.items:
            self.phase = "success"

    @rx.event
    def next_fold(self):
        self.fold = min(self.current_fold + 1, self.deck_len - 1)

    @rx.event
    def prev_fold(self):
        self.fold = max(self.current_fold - 1, 0)

    @rx.event
    def set_active(self, item_id: str):
        self.active_item_id = item_id

    @rx.event
    def clear_active(self):
        self.active_item_id = ""

    @rx.event
    def hover_chunk(self, item_id: str):
        """Source-trace hover — only traced spans set the active item."""
        if item_id:
            self.active_item_id = item_id
            return rx.call_script(
                f"const el = document.getElementById('{item_id}'); if (el) el.scrollIntoView({{ behavior: 'smooth', block: 'nearest' }});"
            )

    @rx.event
    def goto_history(self):
        """Transition to the history view after loading runs from DB."""
        from .database import get_all_runs
        runs = get_all_runs()
        self.history_list = []
        for r in runs:
            t_str = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(r["timestamp"]))
            preview = r["brain_dump"][:60] + "..." if len(r["brain_dump"]) > 60 else r["brain_dump"]
            self.history_list.append(
                HistoryEntry(
                    id=r["id"],
                    timestamp_str=t_str,
                    session_id=r["session_id"],
                    preview=preview,
                )
            )
        self.phase = "history"
        self.fold = 0

    @rx.event
    def close_history(self):
        """Go back to success or compose view."""
        if self.items:
            self.phase = "success"
            self.fold = 0
        else:
            self.phase = "idle"
            self.fold = 1

    @rx.event
    def load_history_item(self, entry_id: int):
        """Load a historical run's data and view the itinerary."""
        from .database import get_run_by_id
        entry = get_run_by_id(entry_id)
        if entry:
            menu_data = json.loads(entry["menu_json"])
            self.brain_dump = entry["brain_dump"]
            self.session_id = entry["session_id"]
            self.items = [
                Item(
                    id=f"item-{i}",
                    dish_name=it.get("dishName", it.get("dish_name", "")),
                    quantity=it.get("quantity", ""),
                    source_trigger=it.get("sourceTrigger", it.get("source_trigger", "")),
                    expert_advice=it.get("expertAdvice", it.get("expert_advice", "")),
                )
                for i, it in enumerate(menu_data["items"])
            ]
            signals = menu_data["signals"]
            self.mood = signals.get("mood", "neutral")
            self.energy = signals.get("energy", "medium")
            self.domain = signals.get("domain", "mixed")
            self.language = signals.get("language", "en")
            
            self.active_item_id = ""
            self.phase = "success"
            self.fold = 0

    @rx.event
    def edit_history_item(self, entry_id: int):
        """Load a historical run's query into the composer to edit it."""
        from .database import get_run_by_id
        entry = get_run_by_id(entry_id)
        if entry:
            self.brain_dump = entry["brain_dump"]
            self.phase = "idle"
            self.fold = 1

    @rx.event
    def start_over(self):
        self.phase = "idle"
        self.brain_dump = ""
        self.workflow_id = ""
        self.items = []
        self.events = []
        self.error = ""
        self.active_item_id = ""
        self.fold = 0
        self.elapsed = 0
        self.beat = ""

    @rx.event
    def compose_key(self, key: str, info: KeyInputInfo):
        """⌘/Ctrl + Enter untangles from the compose sheet."""
        if key == "Enter" and (info["meta_key"] or info["ctrl_key"]):
            return State.deconstruct

    @rx.event
    def print_page(self):
        return rx.call_script("window.print()")

    @rx.event
    def export_json(self):
        payload = {
            "sessionId": self.session_id,
            "menuItems": [
                {
                    "dishName": it.dish_name,
                    "quantity": it.quantity,
                    "sourceTrigger": it.source_trigger,
                    "expertAdvice": it.expert_advice,
                }
                for it in self.items
            ],
            "originalText": self.brain_dump,
            "signals": {
                "mood": self.mood,
                "energy": self.energy,
                "domain": self.domain,
                "language": self.language,
            },
        }
        return rx.download(
            data=json.dumps(payload, indent=2),
            filename=f"untangle-{self.session_id}.json",
        )

    @rx.event
    def export_markdown(self):
        annotated = "".join(
            f"**{c.text}** [{c.item_index}]" if c.kind == "highlight" else c.text
            for c in self.text_chunks
        )
        md = f"# ITINERARY: {self.session_id}\n\n"
        for idx, it in enumerate(self.items):
            md += (
                f"## {idx + 1}. {it.dish_name.upper()}\n"
                f"**QTY:** {it.quantity}\n"
                f'> "{it.expert_advice}"\n\n'
            )
        md += f"---\n## ORIGINAL SOURCE (TRACEABLE)\n\n{annotated}"
        return rx.download(data=md, filename=f"untangle-{self.session_id}.md")

    # ------------------------------------------------------------ background ---

    @rx.event(background=True)
    async def deconstruct(self):
        """Run the NIM request, narrating a synthetic Temporal event stream."""
        async with self:
            if not self.is_input_valid or self.phase == "loading":
                return
            text = self.brain_dump
            self.phase = "loading"
            self.fold = 0
            self.error = ""
            self.items = []
            self.elapsed = 0
            self.beat = "analyzing"
            self.workflow_id = (
                f"untangle-{int(time.time())}-{random.randint(0, 0x7FFFFF):x}"
            )
            self.events = [EventRow(1, "Workflow Execution Started", 0, "workflow scheduled")]
        yield

        start = time.monotonic()
        pending = list(_SYNTHETIC_EVENTS)
        next_id = 2
        task = asyncio.create_task(untangle(text))

        while not task.done():
            await asyncio.sleep(0.25)
            elapsed_ms = int((time.monotonic() - start) * 1000)
            async with self:
                self.elapsed = elapsed_ms // 1000
                while pending and elapsed_ms / 1000 >= pending[0][0]:
                    _, etype, detail, beat = pending.pop(0)
                    self.events = self.events + [EventRow(next_id, etype, elapsed_ms, detail)]
                    self.beat = beat
                    next_id += 1
            yield

        elapsed_ms = int((time.monotonic() - start) * 1000)
        try:
            menu = task.result()
        except Exception as err:  # noqa: BLE001 — surface any failure to the UI
            async with self:
                self.error = str(err) or "Something went wrong."
                self.phase = "error"
            return

        async with self:
            self.events = self.events + [
                EventRow(next_id, "Activity Task Completed", elapsed_ms, "result: ready"),
                EventRow(next_id + 1, "Workflow Execution Completed", elapsed_ms, "workflow done"),
            ]
            self.beat = "done"
            self.items = [
                Item(
                    id=f"item-{i}",
                    dish_name=it.dishName,
                    quantity=it.quantity,
                    source_trigger=it.sourceTrigger,
                    expert_advice=it.expertAdvice,
                )
                for i, it in enumerate(menu.items)
            ]
            self.mood = menu.signals.mood
            self.energy = menu.signals.energy
            self.domain = menu.signals.domain
            self.language = menu.signals.language
            self.session_id = _session_id()
            self.header_color = session_color()
            self.active_item_id = ""
            self.phase = "success"

            # Save run to SQLite database
            from .database import save_run
            items_dict = [
                {
                    "dishName": it.dish_name,
                    "quantity": it.quantity,
                    "sourceTrigger": it.source_trigger,
                    "expertAdvice": it.expert_advice,
                }
                for it in self.items
            ]
            signals_dict = {
                "mood": self.mood,
                "energy": self.energy,
                "domain": self.domain,
                "language": self.language,
            }
            save_run(self.session_id, self.brain_dump, items_dict, signals_dict)
