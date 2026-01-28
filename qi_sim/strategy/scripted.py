import json
from typing import Dict, List, Optional

from ..actions import Build, Craft, Expand, Sell, TrainCannons, Action
from ..state import SimState
from .base import Strategy


class ScriptedStrategy(Strategy):
    def __init__(self, path: str):
        self.actions_by_hour: Dict[int, List[Action]] = {}
        with open(path, "r", encoding="utf-8") as f:
            payload = json.load(f)
        if isinstance(payload, dict):
            items = payload.get("actions", [])
        else:
            items = payload
        for item in items:
            hour = int(item["hour"])
            action = self._parse_action(item)
            self.actions_by_hour.setdefault(hour, []).append(action)

    def decide(self, state: SimState, hour: int) -> List[Action]:
        return list(self.actions_by_hour.get(hour, []))

    def _parse_action(self, item: Dict) -> Action:
        action_type = item["type"]
        if action_type == "build":
            pos = _parse_pos(item.get("pos"))
            return Build(building=item["building"], pos=pos)
        if action_type == "sell":
            return Sell(building_id=int(item["building_id"]))
        if action_type == "craft":
            return Craft(good=item["good"], batch=int(item["batch"]))
        if action_type == "expand":
            pos = _parse_pos(item.get("pos"))
            return Expand(good=item["good"], pos=pos)
        if action_type == "train_cannons":
            return TrainCannons()
        raise ValueError(f"Unknown action type: {action_type}")


def _parse_pos(value: Optional[List[int]]):
    if value is None:
        return None
    return (int(value[0]), int(value[1]))
