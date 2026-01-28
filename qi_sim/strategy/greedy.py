from typing import List, Optional

from ..actions import Build, Expand, TrainCannons, Action
from ..data import (
    BUILDINGS,
    CHECKPOINTS,
    EXPANSION_BASE_COST,
    GOODS_TYPES,
    HORIZON_HOURS,
)
from ..state import SimState
from .base import Strategy


class GreedyStrategy(Strategy):
    def __init__(
        self,
        horizon_hours: int = HORIZON_HOURS,
        reserve_window_hours: int = 12,
        cannon_start_buffer_hours: int = 24,
        signpost_buffer_hours: int = 12,
        alloy_weight: float = 2000.0,
        ap_weight: float = 1.0,
        tile_soft_cap: int = 24,
        avoid_alloy_cost_before_hour: int = 9 * 24,
        min_alloy_before_spend: int = 1500,
        target_euphoria_ratio: float = 1.2,
        supply_focus_window_hours: int = 120,
        supply_ratio_target: float = 0.4,
        max_instant_builds_per_hour: Optional[int] = 6,
        cannon_earliest_hour: int = 0,
        camp_reserved_pos: tuple[int, int] = (17, 8),
    ) -> None:
        self.horizon_hours = horizon_hours
        self.reserve_window_hours = reserve_window_hours
        self.cannon_start_buffer_hours = cannon_start_buffer_hours
        self.signpost_buffer_hours = signpost_buffer_hours
        self.alloy_weight = alloy_weight
        self.ap_weight = ap_weight
        self.tile_soft_cap = tile_soft_cap
        self.avoid_alloy_cost_before_hour = avoid_alloy_cost_before_hour
        self.min_alloy_before_spend = min_alloy_before_spend
        self.target_euphoria_ratio = target_euphoria_ratio
        self.supply_focus_window_hours = supply_focus_window_hours
        self.supply_ratio_target = supply_ratio_target
        self.max_instant_builds_per_hour = max_instant_builds_per_hour
        self.cannon_earliest_hour = cannon_earliest_hour
        self.camp_reserved_pos = camp_reserved_pos

    def decide(self, state: SimState, hour: int) -> List[Action]:
        if hour == 0 and self._camp_status(state, hour) == "none":
            self._reserve_camp_area(state)
        actions: List[Action] = []
        cannon_actions = self._cannon_actions(state, hour)
        if cannon_actions:
            return self._filter_actions(state, cannon_actions)
        actions.extend(self._signpost_actions(state, hour))

        if any(isinstance(a, TrainCannons) for a in actions):
            return self._filter_actions(state, actions)

        cultural = self._maybe_build_cultural(state, hour)
        if cultural is not None:
            if not self._can_build(state, hour, cultural.building):
                return actions
            actions.append(cultural)
            return self._filter_actions(state, actions)

        if self._free_tiles(state) - self._reserved_tile_count(state, hour) < self.tile_soft_cap:
            expand = self._try_expand(state)
            if expand:
                actions.append(expand)

        supply_action = self._maybe_build_supply(state, hour)
        if supply_action is not None:
            actions.append(supply_action)
            return actions

        actions.extend(self._plan_instant_builds(state, hour))

        build = self._choose_build(state, hour)
        if build:
            actions.append(build)
        return self._filter_actions(state, actions)

    def _cannon_actions(self, state: SimState, hour: int) -> List[Action]:
        actions: List[Action] = []
        deadline = CHECKPOINTS["cannons"]["hour"]
        camp = self._camp_status(state, hour)
        camp_type = BUILDINGS["Cannon Camp"]
        latest_start = deadline - camp_type.build_time_hours

        if camp == "none" and hour >= self.cannon_earliest_hour:
            self._clear_camp_reservation(state)
            if self._can_build(state, hour, camp_type.name):
                actions.append(Build(camp_type.name))
            else:
                self._reserve_camp_area(state)

        if camp == "complete" and not state.cannons_trained and self._can_train_cannons(state):
            actions.append(TrainCannons())

        if actions:
            return actions

        return actions

    def _signpost_actions(self, state: SimState, hour: int) -> List[Action]:
        actions: List[Action] = []
        signpost = BUILDINGS["Signpost"]

        for key in ("signposts_day9", "signposts_day10"):
            deadline = CHECKPOINTS[key]["hour"]
            required = CHECKPOINTS[key]["required"]
            if hour < deadline - self.signpost_buffer_hours:
                continue
            count = self._count_completed(state, hour, "Signpost")
            needed = max(0, required - count)
            if needed <= 0:
                continue

            affordable = self._max_affordable(state, signpost)
            build_count = min(needed, affordable)
            for _ in range(build_count):
                if not self._can_build(state, hour, "Signpost"):
                    break
                actions.append(Build("Signpost"))

        return actions

    def _choose_build(self, state: SimState, hour: int) -> Optional[Action]:
        best = None
        best_score = 0.0

        if self._needs_supplies(state, hour):
            candidates = [b for b in BUILDINGS.values() if b.category == "sup"]
        else:
            candidates = [b for b in BUILDINGS.values() if b.category in {"res", "sup", "cul"}]
        for btype in candidates:
            if self._avoid_alloy_cost(state, btype, hour):
                continue
            if not self._can_build(state, hour, btype.name):
                continue
            score = self._score_build(state, hour, btype)
            if score > best_score:
                best_score = score
                best = btype.name

        if best is None:
            return None
        if not self._can_build(state, hour, best):
            return None
        return Build(best)

    def _score_build(self, state: SimState, hour: int, btype) -> float:
        cost_value = self._resource_cost_value(btype.cost_coins, btype.cost_supplies, btype.cost_alloy)
        pop_penalty = self._pop_penalty(state, hour, btype.cost_pop)
        tile_penalty = self._tile_penalty(state, btype.width * btype.height)

        resource_value = 0.0
        ap_value = 0.0
        remaining_hours = max(0, self.horizon_hours - hour)

        if btype.category == "cul":
            ap_value = btype.ap_per_hr * remaining_hours * self.ap_weight
        elif btype.category == "res":
            complete_hour = hour + btype.build_time_hours
            collections = max(0, (self.horizon_hours - complete_hour) // 12)
            if collections > 0:
                base_coin, coin_boost = self._current_res_outputs(state, hour)
                coin_gain = (btype.output_coins_12h * (1 + coin_boost) + base_coin * btype.coin_boost)
                alloy_gain = btype.output_alloy_12h
                modifier = state.last_modifier or 1.0
                resource_value = collections * (
                modifier * self._resource_cost_value(coin_gain, 0, alloy_gain)
            )
        elif btype.category == "sup":
            complete_hour = hour + btype.build_time_hours
            collections = max(0, (self.horizon_hours - complete_hour) // 12)
            if collections > 0:
                base_sup, sup_boost = self._current_sup_outputs(state, hour)
                sup_gain = (btype.output_supplies_12h * (1 + sup_boost) + base_sup * btype.sup_boost)
                alloy_gain = btype.output_alloy_12h
                modifier = state.last_modifier or 1.0
                resource_value = collections * (
                modifier * self._resource_cost_value(0, sup_gain, alloy_gain)
            )

        score = (resource_value + ap_value) / (cost_value + pop_penalty + tile_penalty + 1.0)
        return score

    def _resource_cost_value(self, coins: float, supplies: float, alloy: float) -> float:
        return coins + supplies + alloy * self.alloy_weight

    def _pop_penalty(self, state: SimState, hour: int, pop_cost: int) -> float:
        if pop_cost <= 0:
            return 0.0
        available = state.population_available(hour)
        if available <= 0:
            return 1e9
        if available < pop_cost * 2:
            return 1e5
        return 100.0 * pop_cost

    def _tile_penalty(self, state: SimState, tiles: int) -> float:
        free = self._free_tiles(state) - self._reserved_tile_count(state, state.hour)
        if free < tiles:
            return 1e9
        if free < self.tile_soft_cap:
            return 5_000.0 * tiles
        return 10.0 * tiles

    def _free_tiles(self, state: SimState) -> int:
        return len(state.map.buildable - state.map.occupied)

    def _try_expand(self, state: SimState) -> Optional[Action]:
        best_good = None
        best_qty = 0
        for good in GOODS_TYPES:
            qty = state.resources.goods.get(good, 0)
            if qty > best_qty:
                best_qty = qty
                best_good = good
        if best_good is None:
            return None
        cost = EXPANSION_BASE_COST * (state.expansion_count + 1)
        if best_qty < cost:
            return None
        return Expand(best_good)

    def _current_res_outputs(self, state: SimState, hour: int) -> tuple[float, float]:
        base_coin = 0.0
        coin_boost = 0.0
        for b in state.buildings.values():
            if b.is_complete(hour) and b.building_type.category == "res":
                base_coin += b.building_type.output_coins_12h
                coin_boost += b.building_type.coin_boost
        return base_coin, coin_boost

    def _current_sup_outputs(self, state: SimState, hour: int) -> tuple[float, float]:
        base_sup = 0.0
        sup_boost = 0.0
        for b in state.buildings.values():
            if b.is_complete(hour) and b.building_type.category == "sup":
                base_sup += b.building_type.output_supplies_12h
                sup_boost += b.building_type.sup_boost
        return base_sup, sup_boost

    def _camp_status(self, state: SimState, hour: int) -> str:
        for b in state.buildings.values():
            if b.building_type.name == "Cannon Camp" and not b.sold:
                if b.is_complete(hour):
                    return "complete"
                return "in_progress"
        return "none"

    def _can_build(self, state: SimState, hour: int, building_name: str) -> bool:
        btype = BUILDINGS[building_name]
        reserve = self._reserved_resources(state, hour)
        reserved_tiles = self._reserved_tile_count(state, hour)
        free_tiles = self._free_tiles(state)
        if building_name not in {"Cannon Camp", "Signpost"}:
            if free_tiles - reserved_tiles < btype.width * btype.height:
                return False
        if state.resources.coins < btype.cost_coins:
            return False
        if state.resources.supplies < btype.cost_supplies:
            return False
        if state.resources.alloy < btype.cost_alloy:
            return False
        if building_name not in {"Cannon Camp", "Signpost"}:
            if btype.cost_coins > 0 and state.resources.coins - btype.cost_coins < reserve["coins"]:
                return False
            if btype.cost_supplies > 0 and state.resources.supplies - btype.cost_supplies < reserve["supplies"]:
                return False
            if btype.cost_alloy > 0 and state.resources.alloy - btype.cost_alloy < reserve["alloy"]:
                return False
        if btype.cost_pop > 0 and state.population_available(hour) < btype.cost_pop:
            return False
        pos = state.map.find_first_fit(btype.width, btype.height)
        return pos is not None

    def _count_completed(self, state: SimState, hour: int, building_name: str) -> int:
        return sum(1 for b in state.buildings.values() if b.is_complete(hour) and b.building_type.name == building_name)

    def _max_affordable(self, state: SimState, btype) -> int:
        free = self._free_tiles(state) // (btype.width * btype.height)
        if free <= 0:
            return 0
        coins = int(state.resources.coins // btype.cost_coins) if btype.cost_coins else free
        supplies = int(state.resources.supplies // btype.cost_supplies) if btype.cost_supplies else free
        alloy = int(state.resources.alloy // btype.cost_alloy) if btype.cost_alloy else free
        return max(0, min(free, coins, supplies, alloy))

    def _reserved_resources(self, state: SimState, hour: int) -> dict:
        reserve = {"coins": 0.0, "supplies": 0.0, "alloy": 0.0}

        reserve.update(
            self._reserved_resources_shadow(
                hour=hour,
                cannons_trained=state.cannons_trained,
                camp_status=self._camp_status(state, hour),
                signposts_completed=self._count_completed(state, hour, "Signpost"),
            )
        )

        return reserve

    def _reserved_resources_shadow(
        self,
        hour: int,
        cannons_trained: bool,
        camp_status: str,
        signposts_completed: int,
    ) -> dict:
        reserve = {"coins": 0.0, "supplies": 0.0, "alloy": 0.0}
        cannon_deadline = CHECKPOINTS["cannons"]["hour"]
        if not cannons_trained:
            if hour >= cannon_deadline - self.reserve_window_hours:
                reserve["coins"] += 980_000
                reserve["supplies"] += 840_000
                if camp_status == "none":
                    camp = BUILDINGS["Cannon Camp"]
                    reserve["coins"] += camp.cost_coins
                    reserve["supplies"] += camp.cost_supplies
                    reserve["alloy"] += camp.cost_alloy

        signpost = BUILDINGS["Signpost"]
        for key in ("signposts_day9", "signposts_day10"):
            deadline = CHECKPOINTS[key]["hour"]
            required = CHECKPOINTS[key]["required"]
            if hour < deadline - self.reserve_window_hours:
                continue
            missing = max(0, required - signposts_completed)
            reserve["coins"] += missing * signpost.cost_coins
            reserve["supplies"] += missing * signpost.cost_supplies
            reserve["alloy"] += missing * signpost.cost_alloy

        return reserve

    def _filter_actions(self, state: SimState, actions: List[Action]) -> List[Action]:
        shadow_map = self._clone_map(state)
        shadow_coins = state.resources.coins
        shadow_supplies = state.resources.supplies
        shadow_alloy = state.resources.alloy
        shadow_goods = dict(state.resources.goods)
        shadow_expansions = state.expansion_count
        shadow_demand = state.population_demand(state.hour)
        shadow_used = state.population_used()
        shadow_cannons_trained = state.cannons_trained
        shadow_camp_status = self._camp_status(state, state.hour)
        shadow_signposts = self._count_completed(state, state.hour, "Signpost")
        filtered: List[Action] = []
        for action in actions:
            if isinstance(action, Expand):
                pos = action.pos or shadow_map.find_expansion_fit()
                if pos is None or not shadow_map.can_add_expansion(pos):
                    continue
                cost = EXPANSION_BASE_COST * (shadow_expansions + 1)
                if shadow_goods.get(action.good, 0) < cost:
                    continue
                shadow_map.add_expansion(pos)
                action.pos = pos
                shadow_goods[action.good] -= cost
                shadow_expansions += 1
                filtered.append(action)
                continue
            if isinstance(action, Build):
                btype = BUILDINGS[action.building]
                pos = action.pos or shadow_map.find_first_fit(btype.width, btype.height)
                if pos is None or not shadow_map.can_place_rect(pos[0], pos[1], btype.width, btype.height):
                    continue
                if shadow_coins < btype.cost_coins or shadow_supplies < btype.cost_supplies or shadow_alloy < btype.cost_alloy:
                    continue
                if btype.cost_pop > 0 and (shadow_demand - shadow_used) < btype.cost_pop:
                    continue
                next_coins = shadow_coins - btype.cost_coins
                next_supplies = shadow_supplies - btype.cost_supplies
                next_alloy = shadow_alloy - btype.cost_alloy
                next_used = shadow_used + btype.cost_pop
                next_signposts = shadow_signposts + (1 if btype.name == "Signpost" else 0)
                next_camp_status = shadow_camp_status
                if btype.name == "Cannon Camp":
                    next_camp_status = "in_progress"
                reserve_after = self._reserved_resources_shadow(
                    hour=state.hour,
                    cannons_trained=shadow_cannons_trained,
                    camp_status=next_camp_status,
                    signposts_completed=next_signposts,
                )
                if btype.cost_coins > 0 and next_coins < reserve_after["coins"]:
                    continue
                if btype.cost_supplies > 0 and next_supplies < reserve_after["supplies"]:
                    continue
                if btype.cost_alloy > 0 and next_alloy < reserve_after["alloy"]:
                    continue
                shadow_map.place_rect(shadow_map.rect_tiles(pos[0], pos[1], btype.width, btype.height))
                action.pos = pos
                shadow_coins = next_coins
                shadow_supplies = next_supplies
                shadow_alloy = next_alloy
                shadow_used = next_used
                shadow_signposts = next_signposts
                shadow_camp_status = next_camp_status
                filtered.append(action)
                continue
            if isinstance(action, TrainCannons):
                if shadow_coins < 980_000 or shadow_supplies < 840_000:
                    continue
                next_coins = shadow_coins - 980_000
                next_supplies = shadow_supplies - 840_000
                reserve_after = self._reserved_resources_shadow(
                    hour=state.hour,
                    cannons_trained=True,
                    camp_status=shadow_camp_status,
                    signposts_completed=shadow_signposts,
                )
                if next_coins < reserve_after["coins"]:
                    continue
                if next_supplies < reserve_after["supplies"]:
                    continue
                shadow_coins = next_coins
                shadow_supplies = next_supplies
                shadow_cannons_trained = True
                filtered.append(action)
                continue
            filtered.append(action)
        return filtered

    def _can_train_cannons(self, state: SimState) -> bool:
        return state.resources.coins >= 980_000 and state.resources.supplies >= 840_000


    def _avoid_alloy_cost(self, state: SimState, btype, hour: int) -> bool:
        if btype.cost_alloy == 0:
            return False
        if btype.name in {"Cannon Camp", "Signpost"}:
            return False
        if hour >= self.avoid_alloy_cost_before_hour:
            return False
        return state.resources.alloy < self.min_alloy_before_spend

    def _maybe_build_cultural(self, state: SimState, hour: int) -> Optional[Action]:
        ratio = self._euphoria_ratio(state, hour)
        if ratio >= self.target_euphoria_ratio:
            return None
        if state.population_demand(hour) <= 0:
            return None

        candidates = [b for b in BUILDINGS.values() if b.category == "cul" and b.cost_alloy == 0]
        best = None
        best_score = 0.0
        for btype in candidates:
            if not self._can_build(state, hour, btype.name):
                continue
            cost = self._resource_cost_value(btype.cost_coins, btype.cost_supplies, btype.cost_alloy)
            score = btype.euphoria / (cost + 1.0)
            if score > best_score:
                best_score = score
                best = btype.name
        if best is None:
            return None
        if not self._can_build(state, hour, best):
            return None
        return Build(best)

    def _euphoria_ratio(self, state: SimState, hour: int) -> float:
        demand = 0.0
        provided = 0.0
        for b in state.buildings.values():
            if b.is_complete(hour) and b.building_type.category == "res":
                demand += b.building_type.provides_pop
            if b.is_complete(hour) and b.building_type.category == "cul":
                provided += b.building_type.euphoria
        if demand <= 0:
            return 0.0
        return provided / demand

    def _needs_supplies(self, state: SimState, hour: int) -> bool:
        deadline = CHECKPOINTS["cannons"]["hour"]
        if hour < deadline - self.supply_focus_window_hours:
            return False
        if state.population_demand(hour) <= 0:
            return False
        return state.resources.supplies < 840_000

    def _plan_instant_builds(self, state: SimState, hour: int) -> List[Action]:
        reserve = self._reserved_resources(state, hour)
        reserved_tiles = self._reserved_tile_count(state, hour)
        shadow_coins = state.resources.coins
        shadow_supplies = state.resources.supplies
        shadow_alloy = state.resources.alloy
        shadow_demand = state.population_demand(hour)
        shadow_used = state.population_used()
        shadow_map = self._clone_map(state)

        actions: List[Action] = []
        limit = self.max_instant_builds_per_hour
        if limit is None:
            limit = len(shadow_map.buildable)
        for _ in range(limit):
            candidate = self._best_instant_build(
                hour,
                shadow_coins,
                shadow_supplies,
                shadow_alloy,
                shadow_demand,
                shadow_used,
                shadow_map,
            )
            if candidate is None:
                break
            btype, pos = candidate
            free_tiles = len(shadow_map.buildable - shadow_map.occupied)
            if free_tiles - (btype.width * btype.height) < reserved_tiles:
                break
            shadow_coins -= btype.cost_coins
            shadow_supplies -= btype.cost_supplies
            shadow_alloy -= btype.cost_alloy
            shadow_used += btype.cost_pop
            shadow_demand += btype.provides_pop
            shadow_map.place_rect(shadow_map.rect_tiles(pos[0], pos[1], btype.width, btype.height))

            if shadow_coins < reserve["coins"] or shadow_supplies < reserve["supplies"] or shadow_alloy < reserve["alloy"]:
                break

            actions.append(Build(btype.name))
        return actions

    def _best_instant_build(
        self,
        hour: int,
        coins: float,
        supplies: float,
        alloy: float,
        demand: int,
        used: int,
        shadow_map,
    ):
        best = None
        best_score = 0.0
        candidates = [b for b in BUILDINGS.values() if b.build_time_hours == 0 and b.category in {"res", "sup", "cul"}]
        for btype in candidates:
            if self._avoid_alloy_cost_simple(alloy, hour, btype):
                continue
            if coins < btype.cost_coins or supplies < btype.cost_supplies or alloy < btype.cost_alloy:
                continue
            if btype.cost_pop > 0 and demand - used < btype.cost_pop:
                continue
            pos = shadow_map.find_first_fit(btype.width, btype.height)
            if pos is None:
                continue
            score = self._score_build_simple(hour, btype)
            if score > best_score:
                best_score = score
                best = (btype, pos)
        return best

    def _score_build_simple(self, hour: int, btype) -> float:
        cost_value = self._resource_cost_value(btype.cost_coins, btype.cost_supplies, btype.cost_alloy)
        if btype.category == "cul":
            remaining_hours = max(0, self.horizon_hours - hour)
            value = btype.ap_per_hr * remaining_hours * self.ap_weight
        elif btype.category == "res":
            value = btype.output_coins_12h + btype.output_alloy_12h * self.alloy_weight
        else:
            value = btype.output_supplies_12h + btype.output_alloy_12h * self.alloy_weight
        return value / (cost_value + 1.0)

    def _avoid_alloy_cost_simple(self, alloy: float, hour: int, btype) -> bool:
        if btype.cost_alloy == 0:
            return False
        if btype.name in {"Cannon Camp", "Signpost"}:
            return False
        if hour >= self.avoid_alloy_cost_before_hour:
            return False
        return alloy < self.min_alloy_before_spend

    def _clone_map(self, state: SimState):
        from ..map import MapGrid

        return MapGrid(
            buildable=set(state.map.buildable),
            occupied=set(state.map.occupied),
            blocked=set(state.map.blocked),
            min_x=state.map.min_x,
            max_x=state.map.max_x,
            min_y=state.map.min_y,
            max_y=state.map.max_y,
        )

    def _reserved_tile_count(self, state: SimState, hour: int) -> int:
        tiles = 0
        if self._camp_status(state, hour) == "none":
            camp = BUILDINGS["Cannon Camp"]
            tiles += camp.width * camp.height
        for key in ("signposts_day9", "signposts_day10"):
            deadline = CHECKPOINTS[key]["hour"]
            if hour < deadline - self.signpost_buffer_hours:
                continue
            required = CHECKPOINTS[key]["required"]
            have = self._count_completed(state, hour, "Signpost")
            tiles += max(0, required - have)
        return tiles

    def _reserve_camp_area(self, state: SimState) -> None:
        camp = BUILDINGS["Cannon Camp"]
        tiles = state.map.rect_tiles(self.camp_reserved_pos[0], self.camp_reserved_pos[1], camp.width, camp.height)
        if all(tile in state.map.buildable for tile in tiles):
            state.map.reserve_rect(tiles)

    def _clear_camp_reservation(self, state: SimState) -> None:
        camp = BUILDINGS["Cannon Camp"]
        tiles = state.map.rect_tiles(self.camp_reserved_pos[0], self.camp_reserved_pos[1], camp.width, camp.height)
        state.map.clear_reserved(tiles)

    def _maybe_build_supply(self, state: SimState, hour: int) -> Optional[Action]:
        counts = state.building_counts(hour)
        res_count = sum(counts.get(name, 0) for name, b in BUILDINGS.items() if b.category == "res")
        sup_count = sum(counts.get(name, 0) for name, b in BUILDINGS.items() if b.category == "sup")

        if res_count <= 0:
            return None
        if sup_count >= max(1, int(res_count * self.supply_ratio_target)):
            return None

        candidates = [b for b in BUILDINGS.values() if b.category == "sup" and not self._avoid_alloy_cost(state, b, hour)]
        best = None
        best_score = 0.0
        for btype in candidates:
            if not self._can_build(state, hour, btype.name):
                continue
            score = self._score_build(state, hour, btype)
            if score > best_score:
                best_score = score
                best = btype.name
        if best is None:
            return None
        return Build(best)
