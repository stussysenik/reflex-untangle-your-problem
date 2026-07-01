# Implementation Plan: Untangle Your Problem (Reflex Port)

## Overview
Port the "untangle-your-problem" React + Temporal application to a pure Python stack using Reflex. The app takes a user's brain dump and uses an LLM to deconstruct it into a menu of actionable items, showing a 1:1 source trace.

## Architecture Decisions
- **Framework**: Reflex (Python full-stack), Tailwind V4 plugin for the exact utility classes.
- **State Management**: `rx.State` with `@rx.event(background=True)` + `async with self` yielding progress (simulating the Temporal event stream natively without Temporal overhead).
- **Styling**: Ported `index.css` verbatim to `assets/untangle.css` (paper/duo/fold/print system, fonts via `@import`); custom fonts + the `insight` token registered as real Tailwind utilities in `rxconfig.py`.
- **LLM Integration**: Direct async `httpx` call to NVIDIA NIM (`meta/llama-3.3-70b-instruct`), validated against Pydantic models (equivalent to the Zod schemas). Bounded retry-on-503/timeout added because the free NIM endpoint queues/rejects under capacity.

## Task List

### Phase 1: Foundation (Project Setup & Models)
- [x] Task 1: Scaffold Reflex project structure and static assets (CSS, fonts).
- [x] Task 2: Implement Pydantic schema for the LLM response (`Menu`, `MenuItem`, `Signals`).
- [x] Task 3: Implement the `untangle` generation core function in Python (fetching from NIM_URL).

### Checkpoint: Foundation
- [x] Test the generation function in isolation (`python -m ...generate`) — returns valid Pydantic models.

### Phase 2: State & Core Components
- [x] Task 4: Define `State` including `brain_dump`, `word_count`, `phase`, `error`, `items`, and signals.
- [x] Task 5: Implement the folding UI logic in State (computed `deck`/`panel`/`current_fold`).
- [x] Task 6: Implement background `deconstruct` that yields elapsed seconds + synthetic events during the API call.

### Checkpoint: State Logic
- [x] Verify the UI transitions Brief -> Compose -> Working -> Success (and Error).

### Phase 3: UI Construction
- [x] Task 7: Build `render_brief` and `render_compose` wrapped in `.sheet-flow`.
- [x] Task 8: Build `render_working` / `loading_scene` (synthetic Temporal history + beats).
- [x] Task 9: Build `render_itinerary` (menu cards, session color, signals, exports).
- [x] Task 10: Build `render_source` (trace highlights matching `active_item_id`).

### Checkpoint: Complete
- [x] All views render like the React version (verified via browser screenshots).
- [x] End-to-end flow works against real NVIDIA NIM (Brief → Success, source-trace hover linkage, reset).

## Risks and Mitigations
| Risk | Impact | Mitigation |
|------|--------|------------|
| CSS Animation sync in Reflex | Medium | Reflex supports custom CSS classes and pseudo-states. We will carefully map the `class_name` props and ensure state changes trigger re-renders properly. |
| Temporal replacement | Low | Reflex's `@rx.background` combined with `yield` handles async streams elegantly without needing Temporal. |

## Open Questions
- Addressed in the interactive grilling session.
