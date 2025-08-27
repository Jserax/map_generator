import json
from typing import Dict, Tuple

import numpy as np


# class Cell:
#     def __init__(
#         self,
#         id: int,
#         height: int,
#         biome: int,
#     ):
#         self.id = id
#         self.height = height
#         self.biome = biome
#         self.type = tipe
#         self.population = population
#         self.state = state
#         self.province = province
def get_color(id: int, max_id: int) -> Tuple[int, int, int]:
    color = (256 * 256 * 256) // max_id * id
    r = (color & 0x0000FF) >> 0
    g = (color & 0x00FF00) >> 8
    b = (color & 0xFF0000) >> 16
    return r, g, b


def generate_province():
    provinces = dict()
    for i in data["features"]:
        i = i["properties"]
        province_id = i["province"]
        if province_id not in provinces:
            provinces[province_id] = list()
        provinces[province_id].append()


def init_map_azgaar(
    json_path: str,
    geojson_path: str,
) -> Dict[Dict, Dict]:
    map = dict()
    with open(geojson_path, "r") as file:
        map["geomap"] = json.load(file)["features"]
    with open(json_path, "r") as file:
        map["jsonmap"] = json.load(file)["features"]
    return map
