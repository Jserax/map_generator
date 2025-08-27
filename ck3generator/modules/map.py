import json
from collections import OrderedDict, deque
from typing import Any, Dict, List, Optional, Tuple

from PIL import Image, ImageDraw
from tqdm import tqdm

from .cell import Cell

MIN_ISLES_IN_ISLAND = 6


def get_color(id: int, max_id: int) -> Tuple[int, int, int]:
    assert 0 <= id < max_id
    color = (256 * 256 * 256) // max_id * id
    r = (color & 0x0000FF) >> 0
    g = (color & 0x00FF00) >> 8
    b = (color & 0xFF0000) >> 16
    return r, g, b


class Map:
    def __init__(
        self,
        geojson: str,
        json: str,
        map_width: int = 8192,
        map_height: int = 4096,
        num_provinces: int = 1000,
    ):
        self.geodata = self._read_json(geojson)["features"]
        self.data = self._read_json(json)
        self.map_width = map_width
        self.map_height = map_height

        self.xw = self.data["info"]["width"]
        self.yh = self.data["info"]["height"]
        self.x_offset = self.data["mapCoordinates"]["lonW"]
        self.y_offset = self.data["mapCoordinates"]["latS"]
        self.x_ratio = self.map_width / self.data["mapCoordinates"]["lonT"]
        self.y_ratio = self.map_height / self.data["mapCoordinates"]["latT"]
        self.cells = self._build_cells(self.geodata, self.data)

        self.num_provinces = int(1.1 * num_provinces)

    def _read_json(self, path: str) -> Dict[str, Any]:
        with open(path, "r", encoding="utf8") as file:
            return json.load(file)

    def geo_to_pixel(self, lon: float, lat: float) -> tuple[float, float]:
        return (
            (lon - self.x_offset) * self.x_ratio,
            self.map_height - (lat - self.y_offset) * self.y_ratio,
        )

    def xy_to_pixel(self, x: float, y: float) -> tuple[float, float]:
        return self.map_width * x / self.xw, self.map_height * y / self.yh

    def _build_cells(
        self, geodata: Dict[str, Any], data: Dict[str, Any]
    ) -> Dict[int, Cell]:
        cells = dict()
        max_id = len(data["pack"]["cells"])
        for idx in range(max_id):
            cell_data = data["pack"]["cells"][idx]
            grid_data = data["grid"]["cells"][cell_data["g"]]
            geo_data = geodata[idx]

            cell_id = cell_data["i"]
            x, y = self.xy_to_pixel(*cell_data["p"])
            vert_coords = [
                self.geo_to_pixel(*geo)
                for geo in geo_data["geometry"]["coordinates"][0]
            ]
            neighbors = cell_data["c"]
            area = cell_data["area"]
            height = geo_data["properties"]["height"]
            h = cell_data["h"]
            temp = grid_data["temp"]
            moisture = grid_data["prec"]
            if cell_data["r"]:
                moisture += max(cell_data["fl"] / 10, 2)
            moist_around = [
                data["grid"]["cells"][data["pack"]["cells"][neigh_id]["g"]]["prec"]
                for neigh_id in cell_data["c"]
            ]
            moist_around.append(moisture)
            mean_moist = sum(moist_around) / len(moist_around)
            moisture = round(3 + mean_moist, 0)
            cell_feature = data["pack"]["features"][cell_data["f"]]
            feature_type = cell_feature["type"]
            if (
                cell_feature["type"] == "island"
                and cell_feature["group"] == "continent"
            ):
                feature_type = "continent"
            if (
                cell_feature["type"] == "island"
                and cell_feature["group"] == "isle"
                and cell_feature["cells"] < MIN_ISLES_IN_ISLAND
            ):
                feature_type = "ocean"
            river = cell_data["r"]

            cells[cell_id] = Cell(
                cell_id,
                x,
                y,
                vert_coords,
                neighbors,
                area,
                h,
                height,
                temp,
                moisture,
                feature_type,
                river,
            )
        return cells

    def _build_provinces(self, num_provinces: int = 1000):
        def pregenerate_provinces(
            cells: Dict[str, Any], num_provinces: int = 1000
        ) -> List[Any]:
            target_cells = OrderedDict(
                [
                    (cell.id, cell)
                    for cell in cells.values()
                    if (
                        cell.feature_type == "continent"
                        or cell.feature_type == "island"
                    )
                ]
            )
            provinces_start = []
            for _ in tqdm(range(min(num_provinces, len(target_cells)))):
                target_cells = OrderedDict(
                    sorted(target_cells.items(), key=lambda x: x[1].habit, reverse=True)
                )
                cell_id, cell = target_cells.popitem(last=False)
                provinces_start.append(cell)
                curr_visited = set()
                curr_visited.add(cell_id)
                for neighbor in cell.neighbors:
                    if neighbor not in curr_visited:
                        curr_visited.add(neighbor)
                        if neighbor in target_cells:
                            target_cells[neighbor].habit *= 1 / 3
                        for neighbor in cells[neighbor].neighbors:
                            if neighbor not in curr_visited:
                                curr_visited.add(neighbor)
                                if neighbor in target_cells:
                                    target_cells[neighbor].habit *= 2 / 3
            return provinces_start

        start_cells = pregenerate_provinces(self.cells, num_provinces=num_provinces)
        for cell in tqdm(start_cells):
            start_id = cell.id
            cell.province = start_id
            cell.dist_to_prov = 0
            # visited = set([start_id])
            frontier = deque()
            frontier.append((cell, 0))
            while frontier:
                cur, val = frontier.popleft()
                for i in cur.neighbors:
                    # if i not in visited:
                    to_cell = self.cells[i]
                    val_add = cur.distance(to_cell)
                    if (
                        to_cell.feature_type == "ocean"
                        or to_cell.feature_type == "lake"
                    ):
                        val_add *= 10
                    # visited.add(i)
                    new_val = val + val_add
                    if 1.01 * new_val < to_cell.dist_to_prov:
                        frontier.append((to_cell, new_val))
                        to_cell.dist_to_prov = new_val
                        to_cell.province = start_id
        # for _ in range(1):
        #     provinces_dict = dict()
        #     for cell in self.cells.values():
        #         neighbor_prov = dict()
        #         curr_visited = set()
        #         curr_visited.add(cell.id)
        #         neighbor_prov[cell.province] = neighbor_prov.get(cell.province, 0) + 1
        #         for neighbor in cell.neighbors:
        #             if neighbor not in curr_visited:
        #                 if (
        #                     self.cells[neighbor].feature_type == "lake"
        #                     or self.cells[neighbor].feature_type == "ocean"
        #                 ):
        #                     continue
        #                 curr_visited.add(neighbor)
        #                 neighbor_prov[self.cells[neighbor].province] = (
        #                     neighbor_prov.get(self.cells[neighbor].province, 0) + 2 / 3
        #                 )
        #                 for neighbor in self.cells[neighbor].neighbors:
        #                     if neighbor not in curr_visited:
        #                         if (
        #                             self.cells[neighbor].feature_type == "lake"
        #                             or self.cells[neighbor].feature_type == "ocean"
        #                         ):
        #                             continue
        #                         curr_visited.add(neighbor)
        #                         neighbor_prov[self.cells[neighbor].province] = (
        #                             neighbor_prov.get(self.cells[neighbor].province, 0)
        #                             + 1 / 3
        #                         )
        #         cell.province = max(neighbor_prov, key=neighbor_prov.get)
        provinces_dict = dict()
        uniq_prov = set()
        for cell in self.cells.values():
            if cell.province not in provinces_dict:
                provinces_dict[cell.province] = list()
            provinces_dict[cell.province].append(cell)
            uniq_prov.add(cell.province)
        print(len(uniq_prov))

        return provinces_dict, start_cells

    def plot_provinces(
        self, image_path: str, image_format: str, outline: Optional[bool] = None
    ) -> None:
        img = Image.new("RGB", (8192, 4096))
        draw = ImageDraw.Draw(img)

        for cell in self.cells.values():
            draw.polygon(
                cell.vert_coords,
                fill=cell.color,
                outline=(0, 0, 0) if outline else None,
            )
        img.save(image_path, image_format)
