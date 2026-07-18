"""The folding-paper UI — a 1:1 port of the React sheets into Reflex.

Each render function returns the same DOM the original app produced, reusing the
exact Tailwind class names and the `paper` / `duo` / `sheet-flow` CSS contract so
the Swiss/NASA look, the fold animation, and the print layout all carry over.
"""

from __future__ import annotations

import reflex as rx

from .state import MAX_WORDS, Chunk, EventRow, HistoryEntry, Item, State

# --- Icons (raw SVG for exact fidelity) ------------------------------------

ARROW_RIGHT = (
    '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="2" aria-hidden="true"><path d="M5 12h14M12 5l7 7-7 7"/></svg>'
)
DOWNLOAD_ICON = (
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="1.5" aria-hidden="true"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>'
    '<polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>'
)
INFO_ICON = (
    '<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
    'stroke-width="1.5" aria-hidden="true"><circle cx="12" cy="12" r="10"/>'
    '<line x1="12" y1="16" x2="12" y2="12"/><line x1="12" y1="8" x2="12.01" y2="8"/></svg>'
)

SUBMIT_HINT = "⌘/Ctrl + Enter"

# --- Button variants (ported from src/ds/variants.ts) ----------------------

_BTN_BASE = (
    "group inline-flex items-center justify-center gap-3 self-start px-6 py-3 "
    "sm:px-8 sm:py-4 border-4 border-black font-mono font-bold text-lg sm:text-xl "
    "uppercase tracking-tight leading-none transition-[background-color,color,transform] "
    "duration-100 ease-out active:scale-[0.98]"
)
BTN_ENABLED = _BTN_BASE + " cursor-pointer bg-white text-black hover:bg-black hover:text-white"
BTN_DISABLED = _BTN_BASE + " opacity-50 cursor-not-allowed bg-gray-50 text-gray-400 border-gray-200"


def _arrow(active: bool | rx.Var = True) -> rx.Component:
    cls = "transition-transform duration-200"
    return rx.el.span(
        rx.html(ARROW_RIGHT),
        class_name=rx.cond(active, cls + " group-hover:translate-x-1", cls),
    )


# --- Sheets ----------------------------------------------------------------


def render_brief() -> rx.Component:
    return rx.el.div(
        rx.el.header(
            rx.el.h1(
                "Untangle",
                rx.el.br(),
                "Your",
                rx.el.br(),
                "Problem…",
                class_name=(
                    "font-mono font-bold tracking-tighter uppercase leading-[0.9] "
                    "text-[clamp(1.75rem,9cqi,3.25rem)]"
                ),
            )
        ),
        rx.el.p(
            rx.el.span(
                "This tool deconstructs complex “brain dumps” — the kind that lead to "
                "decision paralysis — into an actionable itinerary.",
                class_name="bg-insight box-decoration-clone px-1 text-black",
            ),
            class_name="font-typewriter text-[clamp(0.8rem,3.6cqi,1rem)] leading-relaxed",
        ),
        rx.el.ol(
            rx.el.li("Type your stream of consciousness."),
            rx.el.li("Don't worry about structure, grammar, or content."),
            rx.el.li("Write it out first — we'll help you untangle it. 🐙"),
            class_name=(
                "font-typewriter text-[clamp(0.75rem,3.2cqi,0.95rem)] list-decimal "
                "list-inside space-y-1.5 text-black/80"
            ),
        ),
        rx.el.div(
            rx.el.button(
                rx.el.span("Start"),
                _arrow(),
                on_click=State.goto_compose,
                class_name=BTN_ENABLED,
            ),
            class_name="mt-auto pt-4",
        ),
        class_name="sheet-flow",
    )


def render_compose() -> rx.Component:
    return rx.el.div(
        rx.el.div(
            rx.el.span(
                "// Brain Dump",
                class_name="text-[10px] font-mono font-bold uppercase tracking-widest text-gray-400",
            ),
            rx.el.span(
                State.word_count,
                "/",
                str(MAX_WORDS),
                class_name=rx.cond(
                    State.over_limit,
                    "text-[10px] font-mono font-bold text-red-500",
                    "text-[10px] font-mono font-bold text-gray-400",
                ),
            ),
            class_name="flex justify-between items-baseline",
        ),
        # Debounced so typing stays local and instant — the controlled `value`
        # only re-syncs after a pause (and on reset), avoiding dropped keystrokes.
        rx.debounce_input(
            rx.el.textarea(
                value=State.brain_dump,
                on_change=State.set_brain_dump,
                on_key_down=State.compose_key,
                placeholder="Begin typing your stream of consciousness…",
                spell_check=False,
                auto_focus=True,
                name="brain_dump",
                class_name=(
                    "flex-grow min-h-0 w-full bg-transparent text-[clamp(0.9rem,3.6cqi,1.1rem)] "
                    "font-typewriter leading-loose resize-none focus:outline-none "
                    "placeholder-gray-300 custom-scrollbar"
                ),
                custom_attrs={"aria-label": "Your brain dump"},
            ),
            debounce_timeout=150,
        ),
        rx.el.div(
            rx.el.div(
                rx.cond(
                    State.items,
                    rx.el.button(
                        rx.el.span("View Itinerary"),
                        _arrow(),
                        on_click=State.view_results,
                        class_name="group inline-flex items-center justify-center gap-2 px-4 py-2 border-2 border-black font-mono font-bold text-xs uppercase tracking-tight transition-[background-color,color,transform] duration-100 ease-out active:scale-[0.98] cursor-pointer bg-white text-black hover:bg-black hover:text-white mr-3",
                    ),
                    rx.fragment(),
                ),
                rx.el.button(
                    "[ History ]",
                    on_click=State.goto_history,
                    class_name="font-mono text-[10px] uppercase tracking-widest hover:text-gray-500 transition-colors cursor-pointer",
                ),
                class_name="flex items-center",
            ),
            rx.el.div(
                rx.el.span(
                    SUBMIT_HINT,
                    class_name="text-[10px] font-mono uppercase tracking-widest text-gray-400 hidden sm:inline mr-3",
                ),
                rx.el.button(
                    rx.el.span("Untangle"),
                    _arrow(State.is_input_valid),
                    on_click=State.deconstruct,
                    disabled=~State.is_input_valid,
                    class_name=rx.cond(State.is_input_valid, BTN_ENABLED, BTN_DISABLED),
                ),
                class_name="flex items-center gap-3 ml-auto",
            ),
            class_name="mt-auto pt-3 flex items-center justify-between gap-3 border-t border-black/10",
        ),
        class_name="sheet-flow",
    )


# --- Loading scene ---------------------------------------------------------

# GSAP-driven SVG beats, reproduced as static glyphs swapped by the active beat.
_BEAT_SUBMIT = (
    '<svg viewBox="0 0 320 110" width="320" height="110" style="overflow:visible">'
    '<g transform="translate(160,55)"><circle cx="0" cy="0" r="26" fill="none" stroke="#000" '
    'stroke-width="2"/><text text-anchor="middle" y="4" font-family="Space Mono,monospace" '
    'font-size="8" fill="#000" letter-spacing="2">SUBMIT</text></g></svg>'
)
_BEAT_ANALYZING = (
    '<svg viewBox="0 0 320 110" width="320" height="110" style="overflow:visible">'
    '<g transform="translate(160,55)"><rect x="-58" y="-19" width="116" height="38" fill="none" '
    'stroke="#000" stroke-width="1.5"/><line x1="-38" y1="0" x2="38" y2="0" stroke="#CCFF00" '
    'stroke-width="3"/><text text-anchor="middle" y="28" font-family="Space Mono,monospace" '
    'font-size="7" fill="#666" letter-spacing="1">WORKFLOW STARTED</text></g></svg>'
)
_BEAT_STRUCTURING = (
    '<svg viewBox="0 0 320 110" width="320" height="110" style="overflow:visible">'
    '<g transform="translate(160,55)"><rect x="-52" y="-17" width="34" height="34" fill="#CCFF00"/>'
    '<rect x="-12" y="-17" width="34" height="34" fill="none" stroke="#000" stroke-width="1.5"/>'
    '<rect x="28" y="-17" width="24" height="34" fill="none" stroke="#000" stroke-width="1.5"/>'
    '<text text-anchor="middle" y="28" font-family="Space Mono,monospace" font-size="7" '
    'fill="#666" letter-spacing="1">ACTIVITY SCHEDULED</text></g></svg>'
)
_BEAT_PERSONALIZING = (
    '<svg viewBox="0 0 320 110" width="320" height="110" style="overflow:visible">'
    '<g transform="translate(160,55)"><circle cx="0" cy="0" r="28" fill="#CCFF00"/>'
    '<circle cx="0" cy="0" r="17" fill="#fff"/><text text-anchor="middle" y="3" '
    'font-family="Space Mono,monospace" font-size="7" fill="#000" letter-spacing="1">ACTIVITY</text>'
    '<text text-anchor="middle" y="28" font-family="Space Mono,monospace" font-size="7" '
    'fill="#666" letter-spacing="1">STARTED</text></g></svg>'
)
_BEAT_DONE = (
    '<svg viewBox="0 0 320 110" width="320" height="110" style="overflow:visible">'
    '<g transform="translate(160,55)"><polyline points="-28,0 -8,20 28,-18" fill="none" '
    'stroke="#CCFF00" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>'
    '<text text-anchor="middle" y="38" font-family="Space Mono,monospace" font-size="7" '
    'fill="#666" letter-spacing="1">COMPLETED</text></g></svg>'
)


def _event_row(ev: EventRow) -> rx.Component:
    return rx.el.div(
        rx.el.span(ev.event_id, class_name="text-gray-300 w-4 flex-shrink-0 text-right"),
        rx.el.span(ev.event_type, class_name="font-bold text-black flex-1 truncate"),
        rx.cond(
            ev.detail != "",
            rx.el.span(ev.detail, class_name="text-gray-400 text-[9px] truncate max-w-[90px]"),
            rx.fragment(),
        ),
        rx.el.span(
            "+", ev.elapsed_ms, "ms",
            class_name="text-gray-300 text-[9px] flex-shrink-0 ml-auto",
        ),
        class_name="px-3 py-1.5 flex items-baseline gap-2 hover:bg-gray-50 transition-colors",
    )


def loading_scene() -> rx.Component:
    return rx.el.div(
        rx.el.div(
            rx.el.div(
                rx.el.h2(
                    "Workflow Execution",
                    class_name="text-base font-sans font-bold tracking-tighter uppercase leading-none",
                ),
                rx.cond(
                    State.workflow_id != "",
                    rx.el.p(
                        State.workflow_id,
                        class_name="font-mono text-[9px] text-gray-400 mt-0.5 tracking-widest truncate max-w-[200px]",
                    ),
                    rx.fragment(),
                ),
            ),
            rx.el.div(
                rx.el.span(
                    "Status",
                    class_name="text-[9px] font-mono uppercase tracking-widest text-gray-500",
                ),
                rx.el.span(
                    State.status_label,
                    class_name="bg-insight text-black px-2 py-0.5 text-[10px] font-mono font-bold tracking-widest uppercase animate-pulse",
                ),
                class_name="flex flex-col items-end gap-1",
            ),
            class_name="flex justify-between items-end border-b-2 border-black pb-2 mb-4",
        ),
        rx.el.div(
            rx.match(
                State.beat,
                ("analyzing", rx.html(_BEAT_ANALYZING)),
                ("structuring", rx.html(_BEAT_STRUCTURING)),
                ("personalizing", rx.html(_BEAT_PERSONALIZING)),
                ("done", rx.html(_BEAT_DONE)),
                rx.html(_BEAT_SUBMIT),
            ),
            class_name="w-full mb-5 flex items-center justify-center",
            style={"height": "110px"},
        ),
        rx.el.div(
            rx.el.div(
                rx.el.span("Workflow History", class_name="font-mono text-[9px] uppercase tracking-widest"),
                rx.el.span(
                    State.event_count, " events", class_name="font-mono text-[9px] text-gray-400"
                ),
                class_name="bg-black text-white px-3 py-1.5 flex justify-between items-center",
            ),
            rx.el.div(
                rx.cond(
                    State.event_count == 0,
                    rx.el.div(
                        "Waiting for worker…",
                        class_name="px-3 py-2 text-gray-300 uppercase tracking-widest text-[9px]",
                    ),
                    rx.foreach(State.events, _event_row),
                ),
                class_name="font-mono text-[10px] divide-y divide-gray-50 max-h-44 overflow-y-auto custom-scrollbar",
            ),
            class_name="border border-gray-100 overflow-hidden",
        ),
        class_name="flex flex-col h-full justify-center max-w-lg mx-auto w-full",
    )


def render_working() -> rx.Component:
    return rx.el.div(
        rx.el.div(
            rx.el.span(
                "// Untangling",
                class_name="text-[10px] font-mono font-bold uppercase tracking-widest text-gray-400",
            ),
            rx.el.span(
                State.elapsed,
                "s · usually ~30s",
                class_name="text-[10px] font-mono font-bold tabular-nums text-gray-400",
            ),
            class_name="flex justify-between items-baseline",
        ),
        rx.el.div(
            loading_scene(),
            class_name="flex-grow min-h-0 overflow-hidden",
        ),
        class_name="sheet-flow",
    )


# --- Success hero (SVG draw-in) --------------------------------------------

SUCCESS_HERO = (
    '<svg viewBox="0 0 100 100" width="80" height="80" aria-hidden="true">'
    '<circle cx="50" cy="50" r="44" fill="none" stroke="#CCFF00" stroke-width="5" '
    'stroke-dasharray="276" stroke-dashoffset="276" stroke-linecap="round" '
    'transform="rotate(-90 50 50)"><animate attributeName="stroke-dashoffset" from="276" '
    'to="0" dur="0.6s" fill="freeze" calcMode="spline" keySplines="0.22 1 0.36 1" keyTimes="0;1"/>'
    '</circle><polyline points="26,52 42,68 74,34" fill="none" stroke="#CCFF00" stroke-width="5" '
    'stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="80" stroke-dashoffset="80">'
    '<animate attributeName="stroke-dashoffset" from="80" to="0" dur="0.4s" begin="0.5s" '
    'fill="freeze" calcMode="spline" keySplines="0.22 1 0.36 1" keyTimes="0;1"/></polyline></svg>'
)


# --- Itinerary -------------------------------------------------------------


def _menu_card(item: Item, index: rx.Var) -> rx.Component:
    active = State.active_item_id == item.id
    number = rx.cond(index + 1 < 10, "0" + (index + 1).to_string(), (index + 1).to_string())
    return rx.el.div(
        rx.el.div(
            rx.el.div(
                rx.el.span(
                    number,
                    class_name="font-mono text-2xl lg:text-3xl font-bold tracking-tighter text-black leading-none",
                ),
                class_name="flex flex-col items-start flex-shrink-0 w-12 lg:w-16 pt-1",
            ),
            rx.el.div(
                rx.el.div(
                    rx.el.div(
                        rx.el.h3(
                            item.dish_name,
                            class_name=rx.cond(
                                active,
                                "font-sans font-black text-lg md:text-xl lg:text-2xl xl:text-3xl uppercase leading-none tracking-tight transition-colors duration-200 bg-insight text-black",
                                "font-sans font-black text-lg md:text-xl lg:text-2xl xl:text-3xl uppercase leading-none tracking-tight transition-colors duration-200 text-black",
                            ),
                        ),
                        rx.el.span(
                            "— ",
                            item.quantity,
                            class_name="font-serif italic text-lg lg:text-xl text-gray-500 lowercase leading-none whitespace-nowrap flex-shrink-0 text-right",
                        ),
                        class_name="flex flex-row justify-between items-baseline w-full gap-4",
                    ),
                    class_name="flex flex-col items-start gap-1 border-b border-gray-100 pb-4 mb-2 lg:border-none lg:pb-0 lg:mb-0",
                ),
                rx.el.p(
                    rx.el.span("ADVICE📚:", class_name="font-bold text-black mr-2"),
                    item.expert_advice,
                    class_name="font-typewriter text-xs lg:text-sm leading-relaxed text-gray-600 max-w-2xl text-justify lg:text-left mt-2 pl-1 border-l-2 border-transparent group-hover:border-insight transition-colors",
                ),
                class_name="flex-1 space-y-3 pt-0",
            ),
            class_name="flex flex-row gap-4 lg:gap-8 items-baseline relative group",
        ),
        on_mouse_enter=State.set_active(item.id),
        on_mouse_leave=State.clear_active,
        id=item.id,
        class_name="cursor-pointer",
    )


def render_itinerary() -> rx.Component:
    return rx.el.div(
        rx.el.header(
            rx.el.div(
                rx.el.h2(
                    "Itinerary_",
                    class_name="text-base font-typewriter font-bold tracking-tight leading-none",
                ),
                rx.el.span(
                    "Batch: ",
                    State.session_id,
                    class_name="text-[10px] font-mono tracking-widest text-black/40 uppercase",
                ),
                class_name="flex flex-col gap-1",
            ),
            rx.el.div(
                rx.el.button(
                    "[ History ]",
                    on_click=State.goto_history,
                    class_name="no-print font-mono text-[10px] uppercase tracking-widest hover:text-gray-500 transition-colors mr-3 cursor-pointer",
                ),
                rx.el.button(
                    "[ Edit ]",
                    on_click=State.go_to_edit,
                    class_name="no-print font-mono text-[10px] uppercase tracking-widest hover:text-gray-500 transition-colors mr-3 cursor-pointer",
                ),
                rx.el.button(
                    "[ New ]",
                    on_click=State.start_over,
                    class_name="no-print font-mono text-[10px] uppercase tracking-widest hover:text-gray-500 transition-colors cursor-pointer",
                ),
                class_name="flex gap-2"
            ),
            class_name="flex justify-between items-end pb-3 border-b-2 border-black",
        ),
        rx.el.div(rx.html(SUCCESS_HERO), class_name="flex items-center justify-center py-6"),
        rx.el.div(
            rx.el.span(
                "= ",
                State.item_count,
                " ",
                State.things_word,
                class_name="font-rubik-spray tracking-wide leading-none text-[clamp(2rem,11cqi,3.5rem)]",
                style={"color": State.header_color},
            ),
            class_name="inline-block bg-white border-4 border-black px-4 py-2 shadow-[6px_6px_0px_0px_rgba(0,0,0,1)] -rotate-1 select-none",
        ),
        rx.el.div(
            rx.el.div(
                rx.foreach(State.items, _menu_card),
                rx.el.div(
                    rx.el.span("Mood: ", State.mood),
                    rx.el.span("Energy: ", State.energy),
                    rx.el.span("Domain: ", State.domain),
                    rx.el.span("Lang: ", State.language),
                    class_name="pt-3 border-t border-gray-100 font-mono text-[9px] uppercase tracking-widest text-gray-400 flex flex-wrap gap-x-4 gap-y-1",
                ),
                class_name="flex flex-col gap-6",
            ),
            class_name="flex-grow min-h-0 overflow-y-auto custom-scrollbar pr-1 pb-4 print-expand",
        ),
        rx.el.div(
            rx.el.div(
                rx.el.button("JSON", on_click=State.export_json, class_name="hover:underline"),
                rx.el.button("Markdown", on_click=State.export_markdown, class_name="hover:underline"),
                class_name="flex gap-5",
            ),
            rx.el.button(
                rx.el.span("Save PDF"),
                rx.html(DOWNLOAD_ICON),
                on_click=State.print_page,
                class_name="flex items-center gap-2 hover:bg-insight hover:text-black px-3 py-1 -mr-3 transition-colors",
            ),
            class_name="mt-auto pt-3 border-t border-black no-print flex flex-wrap justify-between items-center font-mono text-[10px] uppercase tracking-widest gap-3",
        ),
        class_name="sheet-flow",
    )


# --- Source trace ----------------------------------------------------------


def _chunk_span(chunk: Chunk) -> rx.Component:
    is_hi = chunk.kind == "highlight"
    is_active = is_hi & (chunk.item_id == State.active_item_id)
    return rx.el.span(
        chunk.text,
        rx.cond(
            is_hi & (chunk.item_index > 0),
            rx.el.sup(
                "[",
                chunk.item_index,
                "]",
                class_name=rx.cond(
                    is_active,
                    "text-[9px] font-bold ml-0.5 align-super text-black",
                    "text-[9px] font-bold ml-0.5 align-super text-gray-500",
                ),
            ),
            rx.fragment(),
        ),
        on_mouse_enter=State.hover_chunk(chunk.item_id),
        on_focus=State.hover_chunk(chunk.item_id),
        tab_index=rx.cond(is_hi, 0, -1),
        class_name=rx.cond(
            is_active,
            "cursor-pointer bg-insight text-black font-bold px-0.5 outline-none focus:ring-2 focus:ring-black",
            rx.cond(
                is_hi,
                "cursor-pointer text-black font-semibold border-b-2 border-black hover:bg-gray-100 outline-none focus:bg-gray-100",
                "cursor-pointer text-gray-400",
            ),
        ),
    )


def render_source() -> rx.Component:
    return rx.el.div(
        rx.el.span(
            "// Source Trace",
            class_name="text-[10px] font-mono font-bold uppercase tracking-widest text-gray-400",
        ),
        rx.el.div(
            rx.el.div(
                rx.foreach(State.text_chunks, _chunk_span),
                class_name="font-typewriter text-[clamp(0.8rem,3.4cqi,1rem)] leading-loose whitespace-pre-wrap",
            ),
            class_name="flex-grow min-h-0 overflow-y-auto custom-scrollbar pr-1 print-expand",
        ),
        class_name="sheet-flow",
    )


def _history_card(run: HistoryEntry) -> rx.Component:
    return rx.el.div(
        rx.el.div(
            rx.el.div(
                rx.el.span(
                    run.timestamp_str,
                    class_name="font-mono text-xs text-gray-400 font-bold",
                ),
                rx.el.span(
                    run.session_id,
                    class_name="font-mono text-xs font-bold text-black uppercase bg-insight px-1.5 py-0.5",
                ),
                class_name="flex justify-between items-center w-full mb-1",
            ),
            rx.el.p(
                run.preview,
                class_name="font-typewriter text-xs text-gray-700 leading-relaxed text-left",
            ),
            rx.el.div(
                rx.el.button(
                    "[ Load ]",
                    on_click=State.load_history_item(run.id),
                    class_name="font-mono text-[10px] uppercase tracking-wider text-black hover:underline cursor-pointer mr-3",
                ),
                rx.el.button(
                    "[ Edit ]",
                    on_click=State.edit_history_item(run.id),
                    class_name="font-mono text-[10px] uppercase tracking-wider text-black hover:underline cursor-pointer",
                ),
                class_name="flex gap-2 mt-2 justify-end border-t border-gray-100 pt-2",
            ),
            class_name="p-4 border-2 border-black hover:bg-gray-50 transition-colors",
        ),
        class_name="mb-4",
    )


def render_history() -> rx.Component:
    return rx.el.div(
        rx.el.header(
            rx.el.div(
                rx.el.h2(
                    "History_",
                    class_name="text-base font-typewriter font-bold tracking-tight leading-none",
                ),
                class_name="flex flex-col gap-1",
            ),
            rx.el.div(
                rx.el.button(
                    "[ Close ]",
                    on_click=State.close_history,
                    class_name="font-mono text-[10px] uppercase tracking-widest hover:text-gray-500 transition-colors cursor-pointer",
                ),
                class_name="flex gap-2"
            ),
            class_name="flex justify-between items-end pb-3 border-b-2 border-black",
        ),
        rx.el.div(
            rx.cond(
                State.history_list,
                rx.el.div(
                    rx.foreach(State.history_list, _history_card),
                    class_name="flex flex-col",
                ),
                rx.el.div(
                    "No deconstruction history found.",
                    class_name="font-mono text-xs text-gray-400 py-8 text-center",
                ),
            ),
            class_name="flex-grow min-h-0 overflow-y-auto custom-scrollbar pr-1 pb-4",
        ),
        class_name="sheet-flow",
    )


def render_error() -> rx.Component:
    return rx.el.div(
        rx.el.div(
            rx.html(INFO_ICON),
            rx.el.span("Workflow Failed"),
            class_name="text-red-600 font-mono text-sm flex items-center gap-2 font-bold uppercase",
        ),
        rx.el.p(State.error, class_name="font-mono text-xs text-gray-500 break-words"),
        rx.el.button(
            rx.el.span("Try Again"),
            on_click=State.go_to_edit,
            class_name=BTN_ENABLED,
        ),
        class_name="sheet-flow items-start justify-center",
    )
