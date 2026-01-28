from dataclasses import dataclass
from typing import Iterable, List, Optional, Set, Tuple

from .data import EXPANSION_TILE_SIZE, TOWN_HALL_POS, TOWN_HALL_SIZE


Coord = Tuple[int, int]


@dataclass
class MapGrid:
    buildable: Set[Coord]
    occupied: Set[Coord]
    blocked: Set[Coord]
    min_x: int
    max_x: int
    min_y: int
    max_y: int

    @classmethod
    def with_initial_area(cls, width: int, height: int) -> "MapGrid":
        buildable = {(x, y) for x in range(width) for y in range(height)}
        occupied = set()
        grid = cls(
            buildable=buildable,
            occupied=occupied,
            blocked=set(),
            min_x=0,
            max_x=width - 1,
            min_y=0,
            max_y=height - 1,
        )
        th_tiles = grid.rect_tiles(TOWN_HALL_POS[0], TOWN_HALL_POS[1], TOWN_HALL_SIZE[0], TOWN_HALL_SIZE[1])
        grid.occupied.update(th_tiles)
        return grid

    @staticmethod
    def rect_tiles(x: int, y: int, width: int, height: int) -> List[Coord]:
        return [(x + dx, y + dy) for dx in range(width) for dy in range(height)]

    def is_buildable(self, x: int, y: int) -> bool:
        return (x, y) in self.buildable

    def is_free(self, x: int, y: int) -> bool:
        return (x, y) in self.buildable and (x, y) not in self.occupied and (x, y) not in self.blocked

    def can_place_rect(self, x: int, y: int, width: int, height: int) -> bool:
        for tile in self.rect_tiles(x, y, width, height):
            if tile not in self.buildable or tile in self.occupied or tile in self.blocked:
                return False
        return True

    def place_rect(self, tiles: Iterable[Coord]) -> None:
        for tile in tiles:
            self.occupied.add(tile)

    def reserve_rect(self, tiles: Iterable[Coord]) -> None:
        for tile in tiles:
            self.blocked.add(tile)

    def clear_reserved(self, tiles: Iterable[Coord]) -> None:
        for tile in tiles:
            self.blocked.discard(tile)

    def remove_rect(self, tiles: Iterable[Coord]) -> None:
        for tile in tiles:
            self.occupied.discard(tile)

    def find_first_fit(self, width: int, height: int) -> Optional[Coord]:
        for x in range(self.min_x, self.max_x - width + 2):
            for y in range(self.min_y, self.max_y - height + 2):
                if self.can_place_rect(x, y, width, height):
                    return (x, y)
        return None

    def can_add_expansion(self, top_left: Coord) -> bool:
        width, height = EXPANSION_TILE_SIZE
        tiles = self.rect_tiles(top_left[0], top_left[1], width, height)
        if any(tile in self.buildable for tile in tiles):
            return False

        for x, y in tiles:
            neighbors = ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))
            if any(nb in self.buildable for nb in neighbors):
                return True
        return False

    def add_expansion(self, top_left: Coord) -> None:
        width, height = EXPANSION_TILE_SIZE
        tiles = self.rect_tiles(top_left[0], top_left[1], width, height)
        for tile in tiles:
            self.buildable.add(tile)
        xs = [top_left[0], top_left[0] + width - 1]
        ys = [top_left[1], top_left[1] + height - 1]
        self.min_x = min(self.min_x, min(xs))
        self.max_x = max(self.max_x, max(xs))
        self.min_y = min(self.min_y, min(ys))
        self.max_y = max(self.max_y, max(ys))

    def find_expansion_fit(self) -> Optional[Coord]:
        width, height = EXPANSION_TILE_SIZE
        for x in range(self.min_x - width, self.max_x + 2):
            for y in range(self.min_y - height, self.max_y + 2):
                if self.can_add_expansion((x, y)):
                    return (x, y)
        return None
