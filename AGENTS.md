# Repository Guidelines

## Project Structure & Module Organization
This repo is small and single-module. Key files live at the top level:
- `qi_pyomo_model_extended.py`: the main Pyomo MILP model and solver entrypoint.
- `qi_pyomo_README_extended.md`: setup and run notes for the model.
- `QI strategy.md`: source tables and strategy notes that inform model data.

## Build, Test, and Development Commands
Use a Python environment with Pyomo and a MILP solver installed.
```bash
pip install pyomo
# macOS (Homebrew)
brew install cbc
# Conda alternative
conda install -c conda-forge coincbc
```
Run the model (uses CBC by default):
```bash
python qi_pyomo_model_extended.py
```
If you add a different solver, update `solve(..., solver_name=...)` accordingly.

## Coding Style & Naming Conventions
- Python, 4-space indentation, PEP 8 style.
- Use `snake_case` for functions and variables, `UPPER_SNAKE_CASE` for constants.
- Keep model configuration knobs near the top (e.g., `TIME_STEP_MIN`, `HORIZON_DAYS`).
- Prefer clear, explicit data tables (list-of-dicts) for model inputs; keep units noted.

## Testing Guidelines
There are no automated tests in this repo. If you add tests, use `pytest` with:
- Files named `test_*.py` under a `tests/` directory.
- Focus on model invariants (inventory balances, constraints, and solver feasibility).
Run tests with:
```bash
pytest
```

## Commit & Pull Request Guidelines
This directory does not include Git history, so no local conventions are visible.
Use concise, imperative commit subjects (e.g., "Add cannon camp lag constraints").
For PRs, include:
- What changed and why.
- Any solver/version changes.
- A brief run note (command + outcome) if model behavior shifts.

## Configuration & Data Tips
If you change assumptions from `QI strategy.md`, update the embedded data tables and
note any unit or timing changes in `qi_pyomo_README_extended.md`.
