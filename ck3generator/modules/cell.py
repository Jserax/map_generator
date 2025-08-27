from typing import List, Tuple


class Cell:
    def __init__(
        self,
        cell_id: int,
        x: float,
        y: float,
        vert_coords: List[Tuple[float, float]],
        neighbors: List[int],
        area: float,
        h: int,
        height: int,
        temp: int,
        moisture: int,
        feature_type: int,
        river: bool,
    ) -> None:
        self.id = cell_id
        self.x = x
        self.y = y
        self.vert_coords = vert_coords
        self.neighbors = neighbors
        self.area = area
        self.height = height
        self.h = h
        self.temp = temp
        self.moisture = moisture
        self.feature_type = feature_type
        self.river = river

        self.dist_to_prov = float("inf")
        self.province = -1

        self.habit = None
        self.biome = None

    def distance(self, other: "Cell") -> int:
        return int(((self.x - other.x) ** 2 + (self.y - other.y) ** 2) ** 0.5)

    def distance1(self, other: "Cell") -> int:
        return int(abs(self.x - other.x) + abs(self.y - other.y))
