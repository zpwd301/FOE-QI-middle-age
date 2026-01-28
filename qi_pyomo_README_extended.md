# Pyomo model (qi_pyomo_model.py)

This is a **Pyomo MILP skeleton** instantiated from your `QI strategy.md` building tables.

It includes your clarified semantics:
- **Sell refund:** 25% of build cost
- **Expansions:** each expansion consumes **a single type** of goods
- **Town Hall:** fixed 12h income, **not euphoria affected**

## Install
```bash
pip install pyomo
# and install a MIQCP-capable solver:
# mac (Homebrew): brew install scip
# commercial options: gurobi, cplex
```

## Run
```bash
python qi_pyomo_model_extended.py
```
The model defaults to `scip`; change `solver_name` in `solve(...)` if needed.

## What’s implemented
- Building count dynamics (build/sell)
- Coin/supply/alloy inventory with 12h collection production for residences/supplies
- Euphoria modifier via MILP band selection
- Goods crafting batches and goods inventory
- Expansion purchases consuming a single goods type per expansion
- Signpost timing constraints (Day 9 and Day 10)
- AP accumulation (baseline + cultural AP/hr)

## What still needs adding to make the model feasible end-to-end
1) **Cannon camp + 200 cannons purchase decision**
   - Add binary `camp_built[t]` with a 10h lag (or 10h as steps)
   - Add binary `buy_cannons[t]` allowed only when camp completed
   - Apply costs: coins 980k, supplies 840k, output +200 cannons

2) (Optional but recommended) **Construction time lags**
   - Current skeleton assumes instant completion at time t.
   - To model 1h and 10h, introduce `start_build` and `complete_build` with time shift.

3) (Optional) **Goods buildings as gating**
   - If you want to enforce that crafting a good requires at least 1 goods building of that type.

If you want, I can extend the code to include (1) immediately so the solver can find feasible solutions with the cannon checkpoint.
