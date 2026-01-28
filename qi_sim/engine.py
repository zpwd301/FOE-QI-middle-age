from typing import Iterable, List, Optional

from .actions import Build, Craft, Expand, Sell, TrainCannons, Action
from .data import (
    BASE_AP_PER_HOUR,
    BUILDINGS,
    CHECKPOINTS,
    COLLECTION_PERIOD_HOURS,
    CANNON_TRAIN_COST,
    EXPANSION_BASE_COST,
    GOODS_BATCHES,
    INITIAL_MAP_SIZE,
    START_RESOURCES,
    TOWN_HALL_OUTPUT_12H,
)
from .map import MapGrid
from .state import BuildingInstance, Resources, SimState


ACTION_ORDER = (Sell, Craft, Expand, Build, TrainCannons)


def euphoria_modifier(ratio: float) -> float:
    if ratio < 0.21:
        return 0.2
    if ratio <= 0.60:
        return 0.6
    if ratio <= 0.80:
        return 0.8
    if ratio <= 1.20:
        return 1.0
    if ratio <= 1.40:
        return 1.1
    if ratio <= 2.00:
        return 1.2
    return 1.5


def make_initial_state() -> SimState:
    resources = Resources(
        coins=float(START_RESOURCES["coins"]),
        supplies=float(START_RESOURCES["supplies"]),
        alloy=float(START_RESOURCES["alloy"]),
        cannons=int(START_RESOURCES["cannons"]),
        goods=dict(START_RESOURCES["goods"]),
    )
    grid = MapGrid.with_initial_area(INITIAL_MAP_SIZE[0], INITIAL_MAP_SIZE[1])
    return SimState(
        hour=0,
        resources=resources,
        buildings={},
        next_id=1,
        map=grid,
        expansion_count=0,
        ap_total=0.0,
    )


class Engine:
    def __init__(self, strategy, horizon_hours: int, strict: bool = False):
        self.strategy = strategy
        self.horizon_hours = horizon_hours
        self.strict = strict

    def run(self) -> SimState:
        state = make_initial_state()
        for hour in range(self.horizon_hours):
            state.hour = hour
            if hour > 0 and hour % COLLECTION_PERIOD_HOURS == 0:
                self._collect(state, hour)
            actions = list(self.strategy.decide(state, hour))
            placements: List[str] = []
            self._apply_actions(state, actions, hour, placements)
            self._checkpoints(state, hour)
            ap_rate = BASE_AP_PER_HOUR + state.total_ap_rate(hour)
            state.ap_total += ap_rate
            self._record_snapshot(state, hour, ap_rate, placements)
        return state

    def _apply_actions(self, state: SimState, actions: List[Action], hour: int, placements: List[str]) -> None:
        ordered: List[Action] = []
        for action_type in ACTION_ORDER:
            ordered.extend([a for a in actions if isinstance(a, action_type)])
        for action in ordered:
            if isinstance(action, Sell):
                self._sell(state, action, hour)
            elif isinstance(action, Craft):
                self._craft(state, action, hour)
            elif isinstance(action, Expand):
                self._expand(state, action, hour)
            elif isinstance(action, Build):
                instance = self._build(state, action, hour)
                if instance is not None:
                    x, y = instance.pos
                    placements.append(f"{instance.type_id}@{x},{y}#{instance.id}")
            elif isinstance(action, TrainCannons):
                self._train_cannons(state, hour)

    def _collect(self, state: SimState, hour: int) -> None:
        res_buildings = self._completed_by_category(state, hour, "res")
        sup_buildings = self._completed_by_category(state, hour, "sup")
        cul_buildings = self._completed_by_category(state, hour, "cul")

        demand = sum(b.building_type.provides_pop for b in res_buildings)
        provided = sum(b.building_type.euphoria for b in cul_buildings)
        ratio = 0.0 if demand <= 0 else provided / demand
        modifier = euphoria_modifier(ratio)
        state.last_euphoria_ratio = ratio
        state.last_modifier = modifier

        base_coin = sum(b.building_type.output_coins_12h for b in res_buildings)
        base_alloy_res = sum(b.building_type.output_alloy_12h for b in res_buildings)
        coin_boost = sum(b.building_type.coin_boost for b in res_buildings)

        base_sup = sum(b.building_type.output_supplies_12h for b in sup_buildings)
        base_alloy_sup = sum(b.building_type.output_alloy_12h for b in sup_buildings)
        sup_boost = sum(b.building_type.sup_boost for b in sup_buildings)

        coin_prod = base_coin * (1 + coin_boost) * modifier
        sup_prod = base_sup * (1 + sup_boost) * modifier
        alloy_prod = (base_alloy_res + base_alloy_sup) * modifier

        state.resources.coins += coin_prod + TOWN_HALL_OUTPUT_12H["coins"]
        state.resources.supplies += sup_prod + TOWN_HALL_OUTPUT_12H["supplies"]
        state.resources.alloy += alloy_prod + TOWN_HALL_OUTPUT_12H["alloy"]

    def _completed_by_category(self, state: SimState, hour: int, category: str) -> List[BuildingInstance]:
        return [
            b
            for b in state.buildings.values()
            if b.is_complete(hour) and b.building_type.category == category
        ]

    def _build(self, state: SimState, action: Build, hour: int):
        if action.building not in BUILDINGS:
            self._error(state, f"Unknown building: {action.building}")
            return None
        btype = BUILDINGS[action.building]
        if state.resources.coins < btype.cost_coins:
            self._error(state, f"Insufficient coins for {btype.name}")
            return None
        if state.resources.supplies < btype.cost_supplies:
            self._error(state, f"Insufficient supplies for {btype.name}")
            return None
        if state.resources.alloy < btype.cost_alloy:
            self._error(state, f"Insufficient alloy for {btype.name}")
            return None
        if btype.cost_pop > 0 and state.population_available(hour) < btype.cost_pop:
            self._error(state, f"Insufficient population for {btype.name}")
            return None

        pos = action.pos or state.map.find_first_fit(btype.width, btype.height)
        if pos is None:
            self._error(state, f"No space to place {btype.name}")
            return None
        if not state.map.can_place_rect(pos[0], pos[1], btype.width, btype.height):
            self._error(state, f"Invalid placement for {btype.name} at {pos}")
            return None

        complete_hour = hour + btype.build_time_hours
        tiles = state.map.rect_tiles(pos[0], pos[1], btype.width, btype.height)
        state.map.place_rect(tiles)
        instance = BuildingInstance(
            id=state.next_id,
            type_id=btype.name,
            placed_hour=hour,
            complete_hour=complete_hour,
            pos=pos,
            tiles=tiles,
        )
        state.buildings[instance.id] = instance
        state.next_id += 1
        state.resources.coins -= btype.cost_coins
        state.resources.supplies -= btype.cost_supplies
        state.resources.alloy -= btype.cost_alloy
        return instance

    def _sell(self, state: SimState, action: Sell, hour: int) -> None:
        building = state.buildings.get(action.building_id)
        if building is None:
            return self._error(state, f"Unknown building id: {action.building_id}")
        if building.sold or not building.is_complete(hour):
            return self._error(state, f"Cannot sell building {action.building_id}")

        btype = building.building_type
        refund = 0.25
        state.resources.coins += btype.cost_coins * refund
        state.resources.supplies += btype.cost_supplies * refund
        state.resources.alloy += btype.cost_alloy * refund
        building.sold = True
        state.map.remove_rect(building.tiles)

    def _craft(self, state: SimState, action: Craft, hour: int) -> None:
        if action.good not in state.resources.goods:
            return self._error(state, f"Unknown good type: {action.good}")
        if action.batch not in GOODS_BATCHES:
            return self._error(state, f"Unknown goods batch: {action.batch}")
        if not self._has_completed_goods_building(state, hour, action.good):
            return self._error(state, f"No goods building for {action.good}")

        cost = GOODS_BATCHES[action.batch]
        if state.resources.coins < cost["coins"] or state.resources.supplies < cost["supplies"]:
            return self._error(state, f"Insufficient resources to craft {action.good}")

        state.resources.coins -= cost["coins"]
        state.resources.supplies -= cost["supplies"]
        state.resources.goods[action.good] += action.batch

    def _has_completed_goods_building(self, state: SimState, hour: int, good: str) -> bool:
        for b in state.buildings.values():
            if b.is_complete(hour) and b.building_type.category == "goods" and b.building_type.good_type == good:
                return True
        return False

    def _expand(self, state: SimState, action: Expand, hour: int) -> None:
        if action.good not in state.resources.goods:
            return self._error(state, f"Unknown good type: {action.good}")

        cost = EXPANSION_BASE_COST * (state.expansion_count + 1)
        if state.resources.goods[action.good] < cost:
            return self._error(state, f"Insufficient {action.good} goods for expansion")

        pos = action.pos or state.map.find_expansion_fit()
        if pos is None:
            return self._error(state, "No valid expansion location")
        if not state.map.can_add_expansion(pos):
            return self._error(state, f"Invalid expansion location {pos}")

        state.resources.goods[action.good] -= cost
        state.map.add_expansion(pos)
        state.expansion_count += 1

    def _train_cannons(self, state: SimState, hour: int) -> None:
        if state.cannons_trained:
            return self._error(state, "Cannons already trained")
        if not self._has_completed_cannon_camp(state, hour):
            return self._error(state, "Cannon camp not completed")
        if state.resources.coins < CANNON_TRAIN_COST["coins"]:
            return self._error(state, "Insufficient coins for cannons")
        if state.resources.supplies < CANNON_TRAIN_COST["supplies"]:
            return self._error(state, "Insufficient supplies for cannons")

        state.resources.coins -= CANNON_TRAIN_COST["coins"]
        state.resources.supplies -= CANNON_TRAIN_COST["supplies"]
        state.resources.cannons += CANNON_TRAIN_COST["cannons"]
        state.cannons_trained = True

    def _has_completed_cannon_camp(self, state: SimState, hour: int) -> bool:
        for b in state.buildings.values():
            if b.is_complete(hour) and b.building_type.name == "Cannon Camp":
                return True
        return False

    def _checkpoints(self, state: SimState, hour: int) -> None:
        if hour == CHECKPOINTS["cannons"]["hour"]:
            state.checkpoint_results["cannons"] = state.resources.cannons >= CHECKPOINTS["cannons"]["required"]
        if hour == CHECKPOINTS["signposts_day9"]["hour"]:
            state.checkpoint_results["signposts_day9"] = self._count_completed(state, hour, "Signpost") >= CHECKPOINTS["signposts_day9"]["required"]
        if hour == CHECKPOINTS["signposts_day10"]["hour"]:
            state.checkpoint_results["signposts_day10"] = self._count_completed(state, hour, "Signpost") >= CHECKPOINTS["signposts_day10"]["required"]

    def _count_completed(self, state: SimState, hour: int, building_name: str) -> int:
        return sum(1 for b in state.buildings.values() if b.is_complete(hour) and b.building_type.name == building_name)

    def _record_snapshot(self, state: SimState, hour: int, ap_rate: float, placements: List[str]) -> None:
        snapshot = {
            "hour": hour,
            "coins": state.resources.coins,
            "supplies": state.resources.supplies,
            "alloy": state.resources.alloy,
            "cannons": state.resources.cannons,
            "goods": dict(state.resources.goods),
            "ap_total": state.ap_total,
            "ap_rate": ap_rate,
            "euphoria_ratio": state.last_euphoria_ratio,
            "euphoria_modifier": state.last_modifier,
            "pop_demand": state.population_demand(hour),
            "pop_used": state.population_used(),
            "expansions": state.expansion_count,
            "builds": list(placements),
        }
        state.history.append(snapshot)

    def _error(self, state: SimState, message: str) -> None:
        if self.strict:
            raise ValueError(message)
        state.errors.append(f"hour {state.hour}: {message}")
