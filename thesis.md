# Project Thesis & Decision Log

## Objective
Refactor the app to be highly deterministic and performant.

## Rationale & Requirements
- **Deterministic output**: Set the inference temperature to `0.0`.
- **Cerebras API ("The thousand flops")**: Move away from standard APIs to Cerebras for extremely fast inference (`gemma-4-31b` model).
- **No cheap tests**: As instructed, focus entirely on ensuring the main pipeline works cleanly without unit testing overhead.
- **Auto-deployment**: Commits pushed directly to the `main` branch to trigger the production deployment on Render.
- **State Preservation**: Enable back-and-forth editing transitions without clearing input text or results until an explicit "New" (Start Over) intent is triggered.

## Log of Changes
1. **API Swap & Model Tuning**: 
   - Endpoint updated to `https://api.cerebras.ai/v1/chat/completions`.
   - Swapped deprecated `llama-3.3-70b` for `gemma-4-31b`.
   - Disabled strict JSON mode parameter to prevent Gemma token hallucinations, implementing a regex/prefix-based markdown stripper on the response instead.
   - Temperature set to `0.0` for full determinism.
2. **Swift State Persistence**:
   - Added a `go_to_edit` state transition which returns to the compose view without clearing `brain_dump` or `items`.
   - Added an `[ Edit ]` button to the `Itinerary` header.
   - Wired the `Try Again` action in the error pane to `go_to_edit` so users don't lose their input prompt on network/limit errors.
   - Added a `View Itinerary` action on the `Compose` page (visible only when items are generated) to let users toggle back to results without triggering a new generation.
3. **Validation**: 
   - All logic flows successfully compile without strict testing per directives.
   - Project successfully commits and pushes to trigger remote CI/CD (Render).
