from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple


@dataclass(frozen=True)
class BuildingType:
    name: str
    category: str
    width: int
    height: int
    cost_coins: int
    cost_supplies: int
    cost_alloy: int
    cost_pop: int
    build_time_hours: int
    provides_pop: int = 0
    output_coins_12h: int = 0
    output_supplies_12h: int = 0
    output_alloy_12h: int = 0
    coin_boost: float = 0.0
    sup_boost: float = 0.0
    euphoria: int = 0
    ap_per_hr: int = 0
    good_type: Optional[str] = None


BASE_AP_PER_HOUR = 7300
HORIZON_HOURS = 11 * 24
COLLECTION_PERIOD_HOURS = 12
INITIAL_MAP_SIZE = (20, 12)

START_RESOURCES = {
    "coins": 280_000,
    "supplies": 155_000,
    "alloy": 0,
    "cannons": 0,
    "goods": {
        "brick": 32,
        "copper": 32,
        "gunpowder": 32,
        "honey": 32,
        "rope": 32,
    },
}

TOWN_HALL_SIZE = (7, 6)
TOWN_HALL_POS = (0, 0)
TOWN_HALL_OUTPUT_12H = {"coins": 50_000, "supplies": 50_000, "alloy": 15}

GOODS_TYPES = ["brick", "copper", "gunpowder", "honey", "rope"]

GOODS_BATCHES = {
    2: {"coins": 10_000, "supplies": 8_000},
    6: {"coins": 27_000, "supplies": 21_600},
    12: {"coins": 48_000, "supplies": 38_400},
    20: {"coins": 70_000, "supplies": 56_000},
}

EUPHORIA_BANDS = [
    (0.0, 0.20, 0.2),
    (0.21, 0.60, 0.6),
    (0.61, 0.80, 0.8),
    (0.81, 1.20, 1.0),
    (1.21, 1.40, 1.1),
    (1.41, 2.00, 1.2),
    (2.01, float("inf"), 1.5),
]

EXPANSION_TILE_SIZE = (4, 4)
EXPANSION_BASE_COST = 30

CHECKPOINTS = {
    "cannons": {"hour": 5 * 24 + 0, "required": 200},
    "signposts_day9": {"hour": 8 * 24 + 0, "required": 7},
    "signposts_day10": {"hour": 9 * 24 + 0, "required": 14},
}

CANNON_TRAIN_COST = {"coins": 980_000, "supplies": 840_000, "cannons": 200}


def _bt(
    name: str,
    category: str,
    size: Tuple[int, int],
    cost_coins: int,
    cost_supplies: int,
    cost_alloy: int,
    build_time_hours: int,
    provides_pop: int = 0,
    cost_pop: int = 0,
    output_coins_12h: int = 0,
    output_supplies_12h: int = 0,
    output_alloy_12h: int = 0,
    coin_boost: float = 0.0,
    sup_boost: float = 0.0,
    euphoria: int = 0,
    ap_per_hr: int = 0,
    good_type: Optional[str] = None,
) -> BuildingType:
    return BuildingType(
        name=name,
        category=category,
        width=size[0],
        height=size[1],
        cost_coins=cost_coins,
        cost_supplies=cost_supplies,
        cost_alloy=cost_alloy,
        cost_pop=cost_pop,
        build_time_hours=build_time_hours,
        provides_pop=provides_pop,
        output_coins_12h=output_coins_12h,
        output_supplies_12h=output_supplies_12h,
        output_alloy_12h=output_alloy_12h,
        coin_boost=coin_boost,
        sup_boost=sup_boost,
        euphoria=euphoria,
        ap_per_hr=ap_per_hr,
        good_type=good_type,
    )


BUILDINGS: Dict[str, BuildingType] = {
    # Residential
    "Multistorey House": _bt("Multistorey House", "res", (2, 2), 10_000, 0, 0, 0,
                             provides_pop=70, output_coins_12h=12_500, output_alloy_12h=10),
    "Frame House": _bt("Frame House", "res", (2, 2), 30_000, 50_000, 200, 1,
                       provides_pop=110, output_coins_12h=25_000, output_alloy_12h=75),
    "Clapboard House": _bt("Clapboard House", "res", (2, 2), 210_000, 200_000, 1_000, 10,
                           provides_pop=150, output_coins_12h=130_000, output_alloy_12h=250),
    "Mansion": _bt("Mansion", "res", (2, 2), 14_000, 0, 0, 0,
                   provides_pop=60, output_coins_12h=7_500, output_alloy_12h=10, coin_boost=0.10),
    "Brownstone House": _bt("Brownstone House", "res", (2, 2), 42_000, 60_000, 200, 1,
                            provides_pop=90, output_coins_12h=15_000, output_alloy_12h=75, coin_boost=0.10),
    "Town House": _bt("Town House", "res", (2, 2), 294_000, 240_000, 1_000, 10,
                     provides_pop=130, output_coins_12h=78_000, output_alloy_12h=250, coin_boost=0.10),
    "Estate House": _bt("Estate House", "res", (2, 2), 16_000, 0, 0, 0,
                        provides_pop=50, output_coins_12h=3_750, output_alloy_12h=10, coin_boost=0.20),
    "Apartment House": _bt("Apartment House", "res", (2, 2), 48_000, 70_000, 200, 1,
                           provides_pop=80, output_coins_12h=7_500, output_alloy_12h=75, coin_boost=0.20),
    "Manor": _bt("Manor", "res", (2, 2), 336_000, 280_000, 1_000, 10,
                provides_pop=110, output_coins_12h=39_000, output_alloy_12h=250, coin_boost=0.20),

    # Supply
    "Tannery": _bt("Tannery", "sup", (3, 3), 12_000, 0, 0, 0,
                   cost_pop=30, output_supplies_12h=12_000, output_alloy_12h=10),
    "Shoemaker": _bt("Shoemaker", "sup", (3, 3), 36_000, 50_000, 200, 1,
                     cost_pop=60, output_supplies_12h=24_000, output_alloy_12h=75),
    "Bakery": _bt("Bakery", "sup", (4, 3), 84_000, 100_000, 1_000, 10,
                  cost_pop=120, output_supplies_12h=60_000, output_alloy_12h=250),
    "Farm": _bt("Farm", "sup", (4, 5), 16_800, 0, 0, 0,
               cost_pop=30, output_supplies_12h=7_200, output_alloy_12h=10, sup_boost=0.10),
    "Alchemist": _bt("Alchemist", "sup", (3, 2), 50_400, 60_000, 200, 1,
                    cost_pop=60, output_supplies_12h=14_400, output_alloy_12h=75, sup_boost=0.10),
    "Windmill": _bt("Windmill", "sup", (3, 4), 117_600, 120_000, 1_000, 10,
                   cost_pop=120, output_supplies_12h=36_000, output_alloy_12h=250, sup_boost=0.10),
    "Brewery": _bt("Brewery", "sup", (3, 3), 19_200, 0, 0, 0,
                  cost_pop=30, output_supplies_12h=4_800, output_alloy_12h=10, sup_boost=0.20),
    "Spice Trader": _bt("Spice Trader", "sup", (3, 3), 57_600, 70_000, 200, 1,
                        cost_pop=60, output_supplies_12h=9_600, output_alloy_12h=75, sup_boost=0.20),
    "Cooperage": _bt("Cooperage", "sup", (3, 4), 134_400, 140_000, 1_000, 10,
                     cost_pop=120, output_supplies_12h=24_000, output_alloy_12h=250, sup_boost=0.20),

    # Cultural
    "Marketplace": _bt("Marketplace", "cul", (3, 3), 12_000, 0, 0, 0,
                       euphoria=125, ap_per_hr=50),
    "Gallows": _bt("Gallows", "cul", (2, 2), 36_000, 36_000, 100, 1,
                   euphoria=250, ap_per_hr=60),
    "Pillory": _bt("Pillory", "cul", (2, 2), 120_000, 120_000, 500, 10,
                   euphoria=750, ap_per_hr=120),
    "Church": _bt("Church", "cul", (3, 3), 16_800, 0, 0, 0,
                  euphoria=160, ap_per_hr=50),
    "Printer": _bt("Printer", "cul", (3, 3), 50_400, 43_200, 100, 1,
                   euphoria=375, ap_per_hr=130),
    "Doctor": _bt("Doctor", "cul", (3, 3), 168_000, 144_000, 500, 10,
                  euphoria=1_125, ap_per_hr=260),
    "Palace": _bt("Palace", "cul", (4, 4), 19_200, 0, 0, 0,
                  euphoria=225, ap_per_hr=90),
    "Library": _bt("Library", "cul", (4, 4), 57_600, 50_400, 100, 1,
                   euphoria=500, ap_per_hr=200),
    "Cartographer": _bt("Cartographer", "cul", (3, 2), 192_000, 168_000, 500, 10,
                        euphoria=900, ap_per_hr=180),

    # Goods
    "Beekeeper": _bt("Beekeeper", "goods", (3, 3), 45_000, 22_500, 200, 1,
                     cost_pop=100, good_type="honey"),
    "Copper Foundry": _bt("Copper Foundry", "goods", (4, 3), 45_000, 22_500, 200, 1,
                          cost_pop=100, good_type="copper"),
    "Brickworks": _bt("Brickworks", "goods", (4, 3), 45_000, 22_500, 200, 1,
                      cost_pop=100, good_type="brick"),
    "Ropery": _bt("Ropery", "goods", (3, 2), 45_000, 22_500, 200, 1,
                  cost_pop=100, good_type="rope"),
    "Gunpowder Manufactory": _bt("Gunpowder Manufactory", "goods", (3, 3), 45_000, 22_500, 200, 1,
                                 cost_pop=100, good_type="gunpowder"),

    # Military
    "Cannon Camp": _bt("Cannon Camp", "mil", (3, 4), 75_000, 37_500, 1_000, 10,
                       cost_pop=100),

    # Decorations
    "Signpost": _bt("Signpost", "deco", (1, 1), 75_000, 62_500, 200, 0),
}
