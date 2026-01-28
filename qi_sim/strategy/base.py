from typing import List

from ..actions import Action
from ..state import SimState


class Strategy:
    def decide(self, state: SimState, hour: int) -> List[Action]:
        return []
