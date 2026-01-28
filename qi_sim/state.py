from dataclasses import dataclass, field
from typing import Dict, List, Tuple

from .data import BUILDINGS
from .map import MapGrid


@dataclass
class Resources:
    coins: float
    supplies: float
    alloy: float
    cannons: int
    goods: Dict[str, int]


@dataclass
class BuildingInstance:
    id: int
    type_id: str
    placed_hour: int
    complete_hour: int
    pos: Tuple[int, int]
    tiles: List[Tuple[int, int]]
    sold: bool = False

    @property
    def building_type(self):
        return BUILDINGS[self.type_id]

    def is_complete(self, hour: int) -> bool:
        return (not self.sold) and self.complete_hour <= hour

    def counts_for_ap(self, hour: int) -> bool:
        if self.sold:
            return False
        return self.placed_hour <= hour and self.building_type.category == "cul"


@dataclass
class SimState:
    hour: int
    resources: Resources
    buildings: Dict[int, BuildingInstance]
    next_id: int
    map: MapGrid
    expansion_count: int
    ap_total: float
    cannons_trained: bool = False
    last_euphoria_ratio: float = 0.0
    last_modifier: float = 1.0
    history: List[Dict] = field(default_factory=list)
    checkpoint_results: Dict[str, bool] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)

    def building_counts(self, hour: int) -> Dict[str, int]:
        counts: Dict[str, int] = {}
        for b in self.buildings.values():
            if b.is_complete(hour):
                counts[b.type_id] = counts.get(b.type_id, 0) + 1
        return counts

    def population_demand(self, hour: int) -> int:
        total = 0
        for b in self.buildings.values():
            if b.is_complete(hour):
                total += b.building_type.provides_pop
        return total

    def population_used(self) -> int:
        total = 0
        for b in self.buildings.values():
            if b.sold:
                continue
            total += b.building_type.cost_pop
        return total

    def population_available(self, hour: int) -> int:
        return self.population_demand(hour) - self.population_used()

    def total_ap_rate(self, hour: int) -> int:
        total = 0
        for b in self.buildings.values():
            if b.counts_for_ap(hour):
                total += b.building_type.ap_per_hr
        return total
