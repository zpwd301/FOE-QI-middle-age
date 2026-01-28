from dataclasses import dataclass
from typing import Optional, Tuple


@dataclass
class Action:
    pass


@dataclass
class Build(Action):
    building: str
    pos: Optional[Tuple[int, int]] = None


@dataclass
class Sell(Action):
    building_id: int


@dataclass
class Craft(Action):
    good: str
    batch: int


@dataclass
class Expand(Action):
    good: str
    pos: Optional[Tuple[int, int]] = None


@dataclass
class TrainCannons(Action):
    pass
