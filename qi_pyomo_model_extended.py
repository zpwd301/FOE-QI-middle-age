"""
Quantum Incursion — Pyomo MILP skeleton (instantiated from QI strategy.md)

User-confirmed semantics:
- Sell refund: 25% of build cost (coins/supplies/alloy)
- Expansions: each expansion consumes a SINGLE goods type
- Town Hall: fixed 12h production, NOT euphoria-affected

Core mechanics implemented:
- Minute-discretized time steps (configurable, default 60 min for tractability)
- 12-hour collection yields for residences/supplies with euphoria modifier
- Piecewise euphoria modifier modeled as MILP with band selection binaries
- Goods crafting in batches (coins/supplies cost) and goods inventory
- Expansion purchases consuming single-type goods
- Signpost timing constraints (Day 9 and Day 10) + costs and sell refunds
- Baseline AP/hr + cultural AP/hr accumulated continuously

Not yet implemented (placeholders included):
- Explicit goods-building counts + gating crafts on buildings
- Cannon camp build-time lag + the 200 cannons purchase action (needed for feasibility)
- Construction time lags (5s/1h/10h) for all buildings (can be added with completion variables)

"""

from __future__ import annotations
import pyomo.environ as pyo

# -----------------------------
# 0) Config
# -----------------------------
TIME_STEP_MIN = 60              # 60min keeps MILP size manageable; set lower for precision
HORIZON_DAYS = 11
T_STEPS = int(HORIZON_DAYS * 24 * 60 / TIME_STEP_MIN)

COLLECTION_PERIOD_MIN = 12 * 60
COLLECTION_STEPS = int(COLLECTION_PERIOD_MIN / TIME_STEP_MIN)

def is_collection(t: int) -> bool:
    return t % COLLECTION_STEPS == 0

# Hard timestamps (in steps) — adjust as needed
t_day9 = int(9 * 24 * 60 / TIME_STEP_MIN)
t_day10 = int(10 * 24 * 60 / TIME_STEP_MIN)
t_can = int(5.5 * 24 * 60 / TIME_STEP_MIN)   # end Day5 / early Day6 checkpoint

# -----------------------------
# 1) Data (embedded)
# -----------------------------
SELL_REFUND = 0.25
BASE_AP_PER_HR = 7300

START = dict(coins=280000, sup=155000, alloy=0)
GOODS_TYPES = ['brick', 'copper', 'gunpowder', 'honey', 'rope']
START_GOODS_EACH = 32

TOWNHALL_12H = dict(coins=50000, sup=50000, alloy=15)  # not euphoria-affected

RES = [{'name': 'Multistorey House', 'tiles': 4, 'cost_coins': 10000.0, 'cost_sup': 0.0, 'cost_alloy': 0.0, 'pop': 70.0, 'coin_12h': 12500.0, 'alloy_12h': 10.0, 'coin_boost': 0.0}, {'name': 'Frame House', 'tiles': 4, 'cost_coins': 30000.0, 'cost_sup': 50000.0, 'cost_alloy': 200.0, 'pop': 110.0, 'coin_12h': 25000.0, 'alloy_12h': 75.0, 'coin_boost': 0.0}, {'name': 'Clapboard House', 'tiles': 4, 'cost_coins': 210000.0, 'cost_sup': 200000.0, 'cost_alloy': 1000.0, 'pop': 150.0, 'coin_12h': 130000.0, 'alloy_12h': 250.0, 'coin_boost': 0.0}, {'name': 'Mansion', 'tiles': 4, 'cost_coins': 14000.0, 'cost_sup': 0.0, 'cost_alloy': 0.0, 'pop': 60.0, 'coin_12h': 7500.0, 'alloy_12h': 10.0, 'coin_boost': 0.1}, {'name': 'Brownstone House', 'tiles': 4, 'cost_coins': 42000.0, 'cost_sup': 60000.0, 'cost_alloy': 200.0, 'pop': 90.0, 'coin_12h': 15000.0, 'alloy_12h': 75.0, 'coin_boost': 0.1}, {'name': 'Town House', 'tiles': 4, 'cost_coins': 294000.0, 'cost_sup': 240000.0, 'cost_alloy': 1000.0, 'pop': 130.0, 'coin_12h': 78000.0, 'alloy_12h': 250.0, 'coin_boost': 0.1}, {'name': 'Estate House', 'tiles': 4, 'cost_coins': 16000.0, 'cost_sup': 0.0, 'cost_alloy': 0.0, 'pop': 50.0, 'coin_12h': 3750.0, 'alloy_12h': 10.0, 'coin_boost': 0.2}, {'name': 'Apartment House', 'tiles': 4, 'cost_coins': 48000.0, 'cost_sup': 70000.0, 'cost_alloy': 200.0, 'pop': 80.0, 'coin_12h': 7500.0, 'alloy_12h': 75.0, 'coin_boost': 0.2}, {'name': 'Manor', 'tiles': 4, 'cost_coins': 336000.0, 'cost_sup': 280000.0, 'cost_alloy': 1000.0, 'pop': 110.0, 'coin_12h': 39000.0, 'alloy_12h': 250.0, 'coin_boost': 0.2}]
SUP = [{'name': 'Tannery', 'tiles': 9, 'cost_coins': 12000.0, 'cost_sup': 0.0, 'cost_alloy': 0.0, 'pop_cost': 30.0, 'sup_12h': 12000.0, 'alloy_12h': 10.0, 'sup_boost': 0.0}, {'name': 'Shoemaker', 'tiles': 9, 'cost_coins': 36000.0, 'cost_sup': 50000.0, 'cost_alloy': 200.0, 'pop_cost': 60.0, 'sup_12h': 24000.0, 'alloy_12h': 75.0, 'sup_boost': 0.0}, {'name': 'Bakery', 'tiles': 12, 'cost_coins': 84000.0, 'cost_sup': 100000.0, 'cost_alloy': 1000.0, 'pop_cost': 120.0, 'sup_12h': 60000.0, 'alloy_12h': 250.0, 'sup_boost': 0.0}, {'name': 'Farm', 'tiles': 20, 'cost_coins': 16800.0, 'cost_sup': 0.0, 'cost_alloy': 0.0, 'pop_cost': 30.0, 'sup_12h': 7200.0, 'alloy_12h': 10.0, 'sup_boost': 0.1}, {'name': 'Alchemist', 'tiles': 6, 'cost_coins': 50400.0, 'cost_sup': 60000.0, 'cost_alloy': 200.0, 'pop_cost': 60.0, 'sup_12h': 14400.0, 'alloy_12h': 75.0, 'sup_boost': 0.1}, {'name': 'Windmill', 'tiles': 12, 'cost_coins': 117600.0, 'cost_sup': 120000.0, 'cost_alloy': 1000.0, 'pop_cost': 120.0, 'sup_12h': 36000.0, 'alloy_12h': 250.0, 'sup_boost': 0.1}, {'name': 'Brewery', 'tiles': 9, 'cost_coins': 19200.0, 'cost_sup': 0.0, 'cost_alloy': 0.0, 'pop_cost': 30.0, 'sup_12h': 4800.0, 'alloy_12h': 10.0, 'sup_boost': 0.2}, {'name': 'Spice Trader', 'tiles': 9, 'cost_coins': 57600.0, 'cost_sup': 70000.0, 'cost_alloy': 200.0, 'pop_cost': 60.0, 'sup_12h': 9600.0, 'alloy_12h': 75.0, 'sup_boost': 0.2}, {'name': 'Cooperage', 'tiles': 12, 'cost_coins': 134400.0, 'cost_sup': 140000.0, 'cost_alloy': 1000.0, 'pop_cost': 120.0, 'sup_12h': 24000.0, 'alloy_12h': 250.0, 'sup_boost': 0.2}]
CUL = [{'name': 'Marketplace', 'tiles': 9, 'cost_coins': 12000.0, 'cost_sup': 0.0, 'cost_alloy': 0.0, 'euph': 125.0, 'ap_hr': 50.0}, {'name': 'Gallows', 'tiles': 4, 'cost_coins': 36000.0, 'cost_sup': 36000.0, 'cost_alloy': 100.0, 'euph': 250.0, 'ap_hr': 60.0}, {'name': 'Pillory', 'tiles': 4, 'cost_coins': 120000.0, 'cost_sup': 120000.0, 'cost_alloy': 500.0, 'euph': 750.0, 'ap_hr': 120.0}, {'name': 'Church', 'tiles': 9, 'cost_coins': 16800.0, 'cost_sup': 0.0, 'cost_alloy': 0.0, 'euph': 160.0, 'ap_hr': 50.0}, {'name': 'Printer', 'tiles': 9, 'cost_coins': 50400.0, 'cost_sup': 43200.0, 'cost_alloy': 100.0, 'euph': 375.0, 'ap_hr': 130.0}, {'name': 'Doctor', 'tiles': 9, 'cost_coins': 168000.0, 'cost_sup': 144000.0, 'cost_alloy': 500.0, 'euph': 1125.0, 'ap_hr': 260.0}, {'name': 'Palace', 'tiles': 16, 'cost_coins': 19200.0, 'cost_sup': 0.0, 'cost_alloy': 0.0, 'euph': 225.0, 'ap_hr': 90.0}, {'name': 'Library', 'tiles': 16, 'cost_coins': 57600.0, 'cost_sup': 50400.0, 'cost_alloy': 100.0, 'euph': 500.0, 'ap_hr': 200.0}, {'name': 'Cartographer', 'tiles': 6, 'cost_coins': 192000.0, 'cost_sup': 168000.0, 'cost_alloy': 500.0, 'euph': 900.0, 'ap_hr': 180.0}]
EUPH_BANDS = [{'Euphoria state': 'Rebelling', 'lb': 0.0, 'ub': 0.2, 'mod': 0.2}, {'Euphoria state': 'Unruly', 'lb': 0.21, 'ub': 0.6, 'mod': 0.6}, {'Euphoria state': 'Unhappy', 'lb': 0.61, 'ub': 0.8, 'mod': 0.8}, {'Euphoria state': 'Neutral', 'lb': 0.81, 'ub': 1.2, 'mod': 1.0}, {'Euphoria state': 'Content', 'lb': 1.21, 'ub': 1.4, 'mod': 1.1}, {'Euphoria state': 'Happy', 'lb': 1.41, 'ub': 2.0, 'mod': 1.2}, {'Euphoria state': 'Enthusiastic', 'lb': 0.0, 'ub': 1000000000.0, 'mod': 1.5}]

GOODS_BUILDINGS = [{'name': 'Beekeeper', 'tiles': 9, 'good': 'honey'}, {'name': 'Copper Foundry', 'tiles': 12, 'good': 'copper'}, {'name': 'Brickworks', 'tiles': 12, 'good': 'brick'}, {'name': 'Ropery', 'tiles': 6, 'good': 'rope'}, {'name': 'Gunpowder Manufactory', 'tiles': 9, 'good': 'gunpowder'}]
GOODS_BATCHES = [{'qty': 0, 'cost_coins': 10000, 'cost_sup': 8000}, {'qty': 0, 'cost_coins': 27000, 'cost_sup': 21600}, {'qty': 0, 'cost_coins': 48000, 'cost_sup': 38400}, {'qty': 0, 'cost_coins': 70000, 'cost_sup': 56000}]

# Universal goods-building build cost (from doc)
GOODS_BLD_COST = dict(coins=45000, sup=22500, alloy=200, pop=100)

# Cannon Camp and Cannons (from doc)
CANNON_CAMP = dict(tiles=12, coins=75000, sup=37500, alloy=1000, pop=100)
CANNON_200 = dict(coins=980000, sup=840000, cannons=200)

# Signpost (from doc; tiles not specified => treat as 1)
SIGNPOST = dict(tiles=1, coins=75000, sup=62500, alloy=200)
SIGNPOST_BOOST = 0.15
BASE_FIGHT_BOOST = 8.00  # 800% as 8.00 multiplier

# Map tiles
S0 = 20*12 - 7*6  # 198

MAX_EXPANSIONS = 20

def expansion_cost_goods(k: int) -> int:
    return 30 * k  # single-type goods cost


# -----------------------------
# 2) Model builder
# -----------------------------
def build_model() -> pyo.ConcreteModel:
    m = pyo.ConcreteModel(name="QI_MILP")

    # Sets
    m.T = pyo.RangeSet(0, T_STEPS)
    m.TA = pyo.RangeSet(0, T_STEPS-1)  # action indices
    m.K = pyo.RangeSet(1, MAX_EXPANSIONS)

    m.G = pyo.Set(initialize=GOODS_TYPES, ordered=True)
    m.R = pyo.Set(initialize=[r["name"] for r in RES], ordered=True)
    m.S = pyo.Set(initialize=[s["name"] for s in SUP], ordered=True)
    m.U = pyo.Set(initialize=[u["name"] for u in CUL], ordered=True)
    m.B = pyo.Set(initialize=[b["Euphoria state"] for b in EUPH_BANDS], ordered=True)

    # Index helpers
    res = {r["name"]: r for r in RES}
    sup = {s["name"]: s for s in SUP}
    cul = {u["name"]: u for u in CUL}
    band = {b["Euphoria state"]: b for b in EUPH_BANDS}

    # Params: residences
    m.res_tiles = pyo.Param(m.R, initialize={k: int(res[k]["tiles"]) for k in res})
    m.res_cost_coins = pyo.Param(m.R, initialize={k: float(res[k]["cost_coins"]) for k in res})
    m.res_cost_sup = pyo.Param(m.R, initialize={k: float(res[k]["cost_sup"]) for k in res})
    m.res_cost_alloy = pyo.Param(m.R, initialize={k: float(res[k]["cost_alloy"]) for k in res})
    m.res_pop = pyo.Param(m.R, initialize={k: float(res[k]["pop"]) for k in res})
    m.res_coin12 = pyo.Param(m.R, initialize={k: float(res[k]["coin_12h"]) for k in res})
    m.res_alloy12 = pyo.Param(m.R, initialize={k: float(res[k]["alloy_12h"]) for k in res})
    m.res_coinboost = pyo.Param(m.R, initialize={k: float(res[k]["coin_boost"]) for k in res})

    # Params: supplies
    m.sup_tiles = pyo.Param(m.S, initialize={k: int(sup[k]["tiles"]) for k in sup})
    m.sup_cost_coins = pyo.Param(m.S, initialize={k: float(sup[k]["cost_coins"]) for k in sup})
    m.sup_cost_sup = pyo.Param(m.S, initialize={k: float(sup[k]["cost_sup"]) for k in sup})
    m.sup_cost_alloy = pyo.Param(m.S, initialize={k: float(sup[k]["cost_alloy"]) for k in sup})
    m.sup_popcost = pyo.Param(m.S, initialize={k: float(sup[k]["pop_cost"]) for k in sup})
    m.sup_sup12 = pyo.Param(m.S, initialize={k: float(sup[k]["sup_12h"]) for k in sup})
    m.sup_alloy12 = pyo.Param(m.S, initialize={k: float(sup[k]["alloy_12h"]) for k in sup})
    m.sup_supboost = pyo.Param(m.S, initialize={k: float(sup[k]["sup_boost"]) for k in sup})

    # Params: cultural
    m.cul_tiles = pyo.Param(m.U, initialize={k: int(cul[k]["tiles"]) for k in cul})
    m.cul_cost_coins = pyo.Param(m.U, initialize={k: float(cul[k]["cost_coins"]) for k in cul})
    m.cul_cost_sup = pyo.Param(m.U, initialize={k: float(cul[k]["cost_sup"]) for k in cul})
    m.cul_cost_alloy = pyo.Param(m.U, initialize={k: float(cul[k]["cost_alloy"]) for k in cul})
    m.cul_euph = pyo.Param(m.U, initialize={k: float(cul[k]["euph"]) for k in cul})
    m.cul_aphr = pyo.Param(m.U, initialize={k: float(cul[k]["ap_hr"]) for k in cul})

    # Params: euphoria bands
    m.band_lb = pyo.Param(m.B, initialize={k: float(band[k]["lb"]) for k in band})
    m.band_ub = pyo.Param(m.B, initialize={k: float(band[k]["ub"]) for k in band})
    m.band_mod = pyo.Param(m.B, initialize={k: float(band[k]["mod"]) for k in band})

    # Goods batches
    m.Q = pyo.Set(initialize=[int(b["qty"]) for b in GOODS_BATCHES], ordered=True)
    batch = {int(b["qty"]): b for b in GOODS_BATCHES}
    m.batch_cost_coins = pyo.Param(m.Q, initialize={q: int(batch[q]["cost_coins"]) for q in batch})
    m.batch_cost_sup   = pyo.Param(m.Q, initialize={q: int(batch[q]["cost_sup"]) for q in batch})

    # -----------------------------
    # Variables: inventories
    # -----------------------------
    m.coins = pyo.Var(m.T, domain=pyo.NonNegativeReals)
    m.supplies = pyo.Var(m.T, domain=pyo.NonNegativeReals)
    m.alloy = pyo.Var(m.T, domain=pyo.NonNegativeReals)
    m.ap = pyo.Var(m.T, domain=pyo.NonNegativeReals)
    m.cannons = pyo.Var(m.T, domain=pyo.NonNegativeReals)
    m.goods = pyo.Var(m.G, m.T, domain=pyo.NonNegativeIntegers)

    # Building counts
    m.nR = pyo.Var(m.R, m.T, domain=pyo.NonNegativeIntegers)
    m.nS = pyo.Var(m.S, m.T, domain=pyo.NonNegativeIntegers)
    m.nU = pyo.Var(m.U, m.T, domain=pyo.NonNegativeIntegers)
    m.nSign = pyo.Var(m.T, domain=pyo.NonNegativeIntegers)

    # Actions: build/sell
    m.buildR = pyo.Var(m.R, m.TA, domain=pyo.NonNegativeIntegers)
    m.sellR  = pyo.Var(m.R, m.TA, domain=pyo.NonNegativeIntegers)
    m.buildS = pyo.Var(m.S, m.TA, domain=pyo.NonNegativeIntegers)
    m.sellS  = pyo.Var(m.S, m.TA, domain=pyo.NonNegativeIntegers)
    m.buildU = pyo.Var(m.U, m.TA, domain=pyo.NonNegativeIntegers)
    m.sellU  = pyo.Var(m.U, m.TA, domain=pyo.NonNegativeIntegers)
    m.buildSign = pyo.Var(m.TA, domain=pyo.NonNegativeIntegers)
    m.sellSign  = pyo.Var(m.TA, domain=pyo.NonNegativeIntegers)

    # Goods crafting
    m.craft = pyo.Var(m.G, m.Q, m.TA, domain=pyo.NonNegativeIntegers)

    # Expansion purchase: for each expansion k, choose (good type g, time t) at most once
    m.buyExp = pyo.Var(m.K, m.G, m.TA, domain=pyo.Binary)

    # Cannon Camp (10h lag at 60-min steps => 10 steps)
    m.startCamp = pyo.Var(m.TA, domain=pyo.Binary)          # start building camp at time t
    m.campStarted = pyo.Var(m.T, domain=pyo.Binary)         # camp exists / occupies tiles from start onward
    m.campComplete = pyo.Var(m.T, domain=pyo.Binary)        # camp completed (10h after start)
    m.buyCannons = pyo.Var(m.TA, domain=pyo.Binary)         # purchase/train 200 cannons at time t (once)

    # Euphoria band selection (only at collection steps)
    m.bandSel = pyo.Var(m.B, m.T, domain=pyo.Binary)
    m.mod = pyo.Var(m.T, domain=pyo.NonNegativeReals)
    m.D = pyo.Var(m.T, domain=pyo.NonNegativeReals)  # demand (population)
    m.E = pyo.Var(m.T, domain=pyo.NonNegativeReals)  # provided (euphoria)

    # Production helpers (quadratic constraints; requires MIQCP-capable solver)
    m.base_coin = pyo.Var(m.T, domain=pyo.NonNegativeReals)
    m.coin_boost = pyo.Var(m.T, domain=pyo.NonNegativeReals)
    m.coin_base_boost = pyo.Var(m.T, domain=pyo.NonNegativeReals)
    m.coin_prod = pyo.Var(m.TA, domain=pyo.NonNegativeReals)

    m.base_sup = pyo.Var(m.T, domain=pyo.NonNegativeReals)
    m.sup_boost = pyo.Var(m.T, domain=pyo.NonNegativeReals)
    m.sup_base_boost = pyo.Var(m.T, domain=pyo.NonNegativeReals)
    m.sup_prod = pyo.Var(m.TA, domain=pyo.NonNegativeReals)

    m.base_alloy = pyo.Var(m.T, domain=pyo.NonNegativeReals)
    m.alloy_prod = pyo.Var(m.TA, domain=pyo.NonNegativeReals)

    # -----------------------------
    # Initial conditions
    # -----------------------------
    m.init_coins = pyo.Constraint(expr=m.coins[0] == START["coins"])
    m.init_sup = pyo.Constraint(expr=m.supplies[0] == START["sup"])
    m.init_alloy = pyo.Constraint(expr=m.alloy[0] == START["alloy"])
    m.init_ap = pyo.Constraint(expr=m.ap[0] == 0)
    m.init_can = pyo.Constraint(expr=m.cannons[0] == 0)

    m.init_camp_started = pyo.Constraint(expr=m.campStarted[0] == 0)
    m.init_camp_complete = pyo.Constraint(expr=m.campComplete[0] == 0)

    def init_goods(m, g):
        return m.goods[g,0] == START_GOODS_EACH
    m.init_goods = pyo.Constraint(m.G, rule=init_goods)

    def init_R(m, r):
        return m.nR[r,0] == 0
    m.init_R = pyo.Constraint(m.R, rule=init_R)

    def init_S(m, s):
        return m.nS[s,0] == 0
    m.init_S = pyo.Constraint(m.S, rule=init_S)

    def init_U(m, u):
        return m.nU[u,0] == 0
    m.init_U = pyo.Constraint(m.U, rule=init_U)

    m.init_sign = pyo.Constraint(expr=m.nSign[0] == 0)

    # -----------------------------
    # Count dynamics
    # -----------------------------
    m.dyn_R = pyo.Constraint(m.R, m.TA, rule=lambda m,r,t: m.nR[r,t+1] == m.nR[r,t] + m.buildR[r,t] - m.sellR[r,t])
    m.dyn_S = pyo.Constraint(m.S, m.TA, rule=lambda m,s,t: m.nS[s,t+1] == m.nS[s,t] + m.buildS[s,t] - m.sellS[s,t])
    m.dyn_U = pyo.Constraint(m.U, m.TA, rule=lambda m,u,t: m.nU[u,t+1] == m.nU[u,t] + m.buildU[u,t] - m.sellU[u,t])
    m.dyn_sign = pyo.Constraint(m.TA, rule=lambda m,t: m.nSign[t+1] == m.nSign[t] + m.buildSign[t] - m.sellSign[t])

    # Sell caps
    m.sell_cap_R = pyo.Constraint(m.R, m.TA, rule=lambda m,r,t: m.sellR[r,t] <= m.nR[r,t])
    m.sell_cap_S = pyo.Constraint(m.S, m.TA, rule=lambda m,s,t: m.sellS[s,t] <= m.nS[s,t])
    m.sell_cap_U = pyo.Constraint(m.U, m.TA, rule=lambda m,u,t: m.sellU[u,t] <= m.nU[u,t])
    m.sell_cap_sign = pyo.Constraint(m.TA, rule=lambda m,t: m.sellSign[t] <= m.nSign[t])

    # -----------------------------
    # Demand/provided euphoria
    # -----------------------------
    m.demand_def = pyo.Constraint(m.T, rule=lambda m,t: m.D[t] == sum(m.nR[r,t]*m.res_pop[r] for r in m.R))
    m.provided_def = pyo.Constraint(m.T, rule=lambda m,t: m.E[t] == sum(m.nU[u,t]*m.cul_euph[u] for u in m.U))

    # Supply buildings consume population
    m.pop_feasible = pyo.Constraint(m.T, rule=lambda m,t: sum(m.nS[s,t]*m.sup_popcost[s] for s in m.S) + m.campStarted[t]*CANNON_CAMP["pop"] <= m.D[t])

    # -----------------------------
    # Euphoria bands (MILP)
    # -----------------------------
    BIGM = 1e9

    def band_sum(m, t):
        if not is_collection(t):
            return sum(m.bandSel[b,t] for b in m.B) == 0
        return sum(m.bandSel[b,t] for b in m.B) == 1
    m.band_sum = pyo.Constraint(m.T, rule=band_sum)

    # ensure demand positive at collections to avoid division edge
    m.demand_pos = pyo.Constraint(m.T, rule=lambda m,t: pyo.Constraint.Skip if not is_collection(t) else m.D[t] >= 1)

    def band_lb(m, b, t):
        if not is_collection(t):
            return pyo.Constraint.Skip
        return m.E[t] >= m.band_lb[b]*m.D[t] - BIGM*(1 - m.bandSel[b,t])
    m.band_lb_c = pyo.Constraint(m.B, m.T, rule=band_lb)

    def band_ub(m, b, t):
        if not is_collection(t):
            return pyo.Constraint.Skip
        return m.E[t] <= m.band_ub[b]*m.D[t] + BIGM*(1 - m.bandSel[b,t])
    m.band_ub_c = pyo.Constraint(m.B, m.T, rule=band_ub)

    def mod_def(m, t):
        if not is_collection(t):
            return m.mod[t] == 0
        return m.mod[t] == sum(m.band_mod[b]*m.bandSel[b,t] for b in m.B)
    m.mod_def = pyo.Constraint(m.T, rule=mod_def)

    # -----------------------------
    # Production definitions (quadratic)
    # -----------------------------
    m.base_coin_def = pyo.Constraint(
        m.T, rule=lambda m,t: m.base_coin[t] == sum(m.nR[r,t]*m.res_coin12[r] for r in m.R)
    )
    m.coin_boost_def = pyo.Constraint(
        m.T, rule=lambda m,t: m.coin_boost[t] == sum(m.nR[r,t]*m.res_coinboost[r] for r in m.R)
    )
    m.coin_base_boost_def = pyo.Constraint(
        m.T, rule=lambda m,t: m.coin_base_boost[t] == m.base_coin[t] * m.coin_boost[t]
    )

    def coin_prod_def(m, t):
        if not is_collection(t+1):
            return m.coin_prod[t] == 0
        return m.coin_prod[t] == m.mod[t+1] * (m.base_coin[t] + m.coin_base_boost[t])
    m.coin_prod_def = pyo.Constraint(m.TA, rule=coin_prod_def)

    m.base_sup_def = pyo.Constraint(
        m.T, rule=lambda m,t: m.base_sup[t] == sum(m.nS[s,t]*m.sup_sup12[s] for s in m.S)
    )
    m.sup_boost_def = pyo.Constraint(
        m.T, rule=lambda m,t: m.sup_boost[t] == sum(m.nS[s,t]*m.sup_supboost[s] for s in m.S)
    )
    m.sup_base_boost_def = pyo.Constraint(
        m.T, rule=lambda m,t: m.sup_base_boost[t] == m.base_sup[t] * m.sup_boost[t]
    )

    def sup_prod_def(m, t):
        if not is_collection(t+1):
            return m.sup_prod[t] == 0
        return m.sup_prod[t] == m.mod[t+1] * (m.base_sup[t] + m.sup_base_boost[t])
    m.sup_prod_def = pyo.Constraint(m.TA, rule=sup_prod_def)

    m.base_alloy_def = pyo.Constraint(
        m.T,
        rule=lambda m,t: m.base_alloy[t]
        == sum(m.nR[r,t]*m.res_alloy12[r] for r in m.R)
        + sum(m.nS[s,t]*m.sup_alloy12[s] for s in m.S),
    )

    def alloy_prod_def(m, t):
        if not is_collection(t+1):
            return m.alloy_prod[t] == 0
        return m.alloy_prod[t] == m.mod[t+1] * m.base_alloy[t]
    m.alloy_prod_def = pyo.Constraint(m.TA, rule=alloy_prod_def)

    # -----------------------------
    # Expansions and tile capacity (count-based)
    # -----------------------------
    # Each expansion k can be purchased at most once (choose one good type and time)
    m.exp_once = pyo.Constraint(m.K, rule=lambda m,k: sum(m.buyExp[k,g,t] for g in m.G for t in m.TA) <= 1)

    # Goods consumption dynamics (single good type per expansion)
    def dyn_goods(m, g, t):
        crafted = sum(q * m.craft[g,q,t] for q in m.Q)
        spent = sum(expansion_cost_goods(k) * m.buyExp[k,g,t] for k in m.K)
        return m.goods[g,t+1] == m.goods[g,t] + crafted - spent
    m.dyn_goods = pyo.Constraint(m.G, m.TA, rule=dyn_goods)

    def tiles_available(m, t):
        # available = S0 + 16 * number of expansions purchased up to t (any good type)
        exp_count = sum(m.buyExp[k,g,tt] for k in m.K for g in m.G for tt in m.TA if tt <= t)
        return S0 + 16 * exp_count

    def tile_cap(m, t):
        used = (
            sum(m.nR[r,t]*m.res_tiles[r] for r in m.R)
            + sum(m.nS[s,t]*m.sup_tiles[s] for s in m.S)
            + sum(m.nU[u,t]*m.cul_tiles[u] for u in m.U)
            + m.nSign[t]*SIGNPOST["tiles"]
            + m.campStarted[t]*CANNON_CAMP["tiles"]
        )
        return used <= tiles_available(m, t)
    m.tile_cap = pyo.Constraint(m.T, rule=tile_cap)

    # -----------------------------
    # Inventory dynamics: coins, supplies, alloy
    # -----------------------------
    def dyn_coins(m, t):
        # costs
        build_cost = (
            sum(m.buildR[r,t]*m.res_cost_coins[r] for r in m.R)
            + sum(m.buildS[s,t]*m.sup_cost_coins[s] for s in m.S)
            + sum(m.buildU[u,t]*m.cul_cost_coins[u] for u in m.U)
            + m.buildSign[t]*SIGNPOST["coins"]
            + sum(m.craft[g,q,t]*m.batch_cost_coins[q] for g in m.G for q in m.Q)
            + m.startCamp[t]*CANNON_CAMP["coins"]
            + m.buyCannons[t]*CANNON_200["coins"]
        )
        refund = SELL_REFUND * (
            sum(m.sellR[r,t]*m.res_cost_coins[r] for r in m.R)
            + sum(m.sellS[s,t]*m.sup_cost_coins[s] for s in m.S)
            + sum(m.sellU[u,t]*m.cul_cost_coins[u] for u in m.U)
            + m.sellSign[t]*SIGNPOST["coins"]
        )
        townhall = TOWNHALL_12H["coins"] if is_collection(t+1) else 0
        return m.coins[t+1] == m.coins[t] - build_cost + refund + townhall + m.coin_prod[t]
    m.dyn_coins = pyo.Constraint(m.TA, rule=dyn_coins)

    def dyn_sup(m, t):
        build_cost = (
            sum(m.buildR[r,t]*m.res_cost_sup[r] for r in m.R)
            + sum(m.buildS[s,t]*m.sup_cost_sup[s] for s in m.S)
            + sum(m.buildU[u,t]*m.cul_cost_sup[u] for u in m.U)
            + m.buildSign[t]*SIGNPOST["sup"]
            + sum(m.craft[g,q,t]*m.batch_cost_sup[q] for g in m.G for q in m.Q)
            + m.startCamp[t]*CANNON_CAMP["sup"]
            + m.buyCannons[t]*CANNON_200["sup"]
        )
        refund = SELL_REFUND * (
            sum(m.sellR[r,t]*m.res_cost_sup[r] for r in m.R)
            + sum(m.sellS[s,t]*m.sup_cost_sup[s] for s in m.S)
            + sum(m.sellU[u,t]*m.cul_cost_sup[u] for u in m.U)
            + m.sellSign[t]*SIGNPOST["sup"]
        )
        townhall = TOWNHALL_12H["sup"] if is_collection(t+1) else 0
        return m.supplies[t+1] == m.supplies[t] - build_cost + refund + townhall + m.sup_prod[t]
    m.dyn_supplies = pyo.Constraint(m.TA, rule=dyn_sup)

    def dyn_alloy(m, t):
        build_cost = (
            sum(m.buildR[r,t]*m.res_cost_alloy[r] for r in m.R)
            + sum(m.buildS[s,t]*m.sup_cost_alloy[s] for s in m.S)
            + sum(m.buildU[u,t]*m.cul_cost_alloy[u] for u in m.U)
            + m.buildSign[t]*SIGNPOST["alloy"]
            + m.startCamp[t]*CANNON_CAMP["alloy"]
        )
        refund = SELL_REFUND * (
            sum(m.sellR[r,t]*m.res_cost_alloy[r] for r in m.R)
            + sum(m.sellS[s,t]*m.sup_cost_alloy[s] for s in m.S)
            + sum(m.sellU[u,t]*m.cul_cost_alloy[u] for u in m.U)
            + m.sellSign[t]*SIGNPOST["alloy"]
        )
        townhall = TOWNHALL_12H["alloy"] if is_collection(t+1) else 0
        return m.alloy[t+1] == m.alloy[t] - build_cost + refund + townhall + m.alloy_prod[t]
    m.dyn_alloy = pyo.Constraint(m.TA, rule=dyn_alloy)

    # AP accumulation
    def dyn_ap(m, t):
        step_hours = TIME_STEP_MIN / 60.0
        ap_rate = BASE_AP_PER_HR + sum(m.nU[u,t]*m.cul_aphr[u] for u in m.U)
        return m.ap[t+1] == m.ap[t] + ap_rate * step_hours
    m.dyn_ap = pyo.Constraint(m.TA, rule=dyn_ap)

    # -----------------------------
    # Cannon camp build (10h lag) + cannon purchase
    # -----------------------------
    # Start camp at most once
    m.camp_start_once = pyo.Constraint(expr=sum(m.startCamp[t] for t in m.TA) <= 1)

    # campStarted[t] = 1 iff camp has been started at or before t-1 (monotone)
    def camp_started_def(m, t):
        if t == 0:
            return pyo.Constraint.Skip
        return m.campStarted[t] == sum(m.startCamp[tt] for tt in m.TA if tt <= t-1)
    m.camp_started_def = pyo.Constraint(m.T, rule=camp_started_def)

    # campComplete[t] = 1 iff camp was started at or before t-10 (monotone); 10h = 10 steps at 60-min steps
    CAMP_LAG = 10
    def camp_complete_def(m, t):
        if t < CAMP_LAG:
            return m.campComplete[t] == 0
        return m.campComplete[t] == sum(m.startCamp[tt] for tt in m.TA if tt <= t-CAMP_LAG)
    m.camp_complete_def = pyo.Constraint(m.T, rule=camp_complete_def)

    # Allow buying 200 cannons only if camp complete at time t
    m.buy_requires_complete = pyo.Constraint(m.TA, rule=lambda m,t: m.buyCannons[t] <= m.campComplete[t])

    # Buy cannons at most once
    m.buy_once = pyo.Constraint(expr=sum(m.buyCannons[t] for t in m.TA) <= 1)

    # Cannons inventory update (+200 when purchased)
    m.dyn_can = pyo.Constraint(m.TA, rule=lambda m,t: m.cannons[t+1] == m.cannons[t] + CANNON_200["cannons"] * m.buyCannons[t])


    # -----------------------------
    # Hard constraints: signposts and cannons checkpoint
    # -----------------------------
    m.sign_day9 = pyo.Constraint(expr=m.nSign[t_day9] >= 7)
    m.sign_day10 = pyo.Constraint(expr=m.nSign[t_day10] >= 14)
    m.cannon_checkpoint = pyo.Constraint(expr=m.cannons[t_can] >= 200)

    # -----------------------------
    # Objective
    # -----------------------------
    m.obj = pyo.Objective(expr=m.ap[T_STEPS], sense=pyo.maximize)

    return m


def solve(m: pyo.ConcreteModel, solver_name: str = "scip"):
    solver = pyo.SolverFactory(solver_name)
    return solver.solve(m, tee=True)


if __name__ == "__main__":
    m = build_model()
    results = solve(m, solver_name="scip")
    if results.solver.termination_condition == pyo.TerminationCondition.optimal:
        print("AP_end:", pyo.value(m.ap[T_STEPS]))
    else:
        print("Solve status:", results.solver.termination_condition)
