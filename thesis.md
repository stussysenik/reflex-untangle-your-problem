# Project Thesis & Decision Log

## Objective
Refactor the app to be highly deterministic and performant.

## Rationale & Requirements
- **Deterministic output**: Set the inference temperature to `0.0`.
- **Cerebras API ("The thousand flops")**: Move away from standard APIs to Cerebras for extremely fast inference (`llama-3.3-70b` model).
- **No cheap tests**: As instructed, focus entirely on ensuring the main pipeline works cleanly without unit testing overhead.
- **Auto-deployment**: Commits pushed directly to the `main` branch to trigger the production deployment on Render.

## Log of Changes
1. **API Swap**: 
   - Endpoint updated to `https://api.cerebras.ai/v1/chat/completions`.
   - Keys updated to expect `CEREBRAS_API_KEY`.
2. **Model Specs**:
   - Model explicitly set to `llama-3.3-70b`.
   - `temperature: 0.0` to enforce JSON object determinism on every prompt input.
3. **Validation**: 
   - All logic flows successfully compile without strict testing per directives.
   - Project successfully commits and pushes to trigger remote CI/CD (Render).
