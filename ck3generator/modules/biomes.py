import json
import random
from typing import Any, Dict, Tuple

import yaml
from PIL import Image, ImageDraw

min_isle_in_island = 8

geojson_path = "Senia Cells 2024-11-01-12-41.geojson"
json_path = "Senia Full 2024-11-01-12-41.json"
with open(geojson_path, "r", encoding="utf8") as file:
    geodata = json.load(file)["features"]
with open(json_path, "r", encoding="utf8") as file:
    data = json.load(file)
MapWidth, MapHeight = 8192, 4096
XOffset, YOffset = data["mapCoordinates"]["lonW"], data["mapCoordinates"]["latS"]
XRatio, YRatio = (
    MapWidth / data["mapCoordinates"]["lonT"],
    MapHeight / data["mapCoordinates"]["latT"],
)

xw, yh = data["info"]["width"], data["info"]["height"]


def GeoToPixel(lon, lat):
    return (
        (lon - XOffset) * XRatio,
        MapHeight - (lat - YOffset) * YRatio,
    )


def xytopixel(x, y):
    return MapWidth * x / xw, MapHeight * y / yh


def get_color(id: int, max_id: int) -> Tuple[int, int, int]:
    assert 0 <= id < max_id
    color = (256 * 256 * 256) // max_id * id
    r = (color & 0x0000FF) >> 0
    g = (color & 0x00FF00) >> 8
    b = (color & 0xFF0000) >> 16
    return r, g, b


def calc_biomes_chances(height, temp, moisture, biomes_id):
    if height >= 800:
        if temp >= 12:
            return biomes_id["Desert Mountain"]
        else:
            return biomes_id["Mountain"]
    elif height >= 500 and height < 800:
        return biomes_id["Hills"]
    else:
        if temp > 14:
            if moisture >= 8:
                return biomes_id["Jungle"]
            elif 4 <= moisture < 8 and random.random() < 0.2:
                return biomes_id["Oasis"]
            else:
                return biomes_id["Desert"]

        elif 10 <= temp < 14 and moisture < 6:
            return biomes_id["Drylands"]
        elif 6 <= temp < 10 and moisture < 12:
            return biomes_id["Steppe"]
        elif 1 <= temp < 6:
            if moisture >= 15:
                return biomes_id["Floodplains"]
            elif moisture >= 8 and moisture < 14:
                return biomes_id["Forest"]
            elif moisture >= 6 and moisture < 8:
                return biomes_id["Farmland"]
            else:
                return biomes_id["Plains"]

        elif temp < 1:
            if moisture >= 8:
                return biomes_id["Wetland"]
            else:
                return biomes_id["Taiga"]

    return random.choices(
        [biomes_id["Plains"], biomes_id["Farmland"], biomes_id["Forest"]],
        weights=[0.6, 0.2, 0.2],
    )[0]


def calc_basic_biomes_chances(height, temp, moisture, biomes_id, biomes_habit):
    if height >= 800:
        return biomes_id["Mountain"], biomes_habit["Mountain"]
    elif height >= 500 and height < 800:
        return biomes_id["Hills"], biomes_habit["Hills"]
    else:
        if temp >= 19:
            return biomes_id["Desert"], biomes_habit["Desert"]
        elif 13 <= temp < 19:
            if moisture < 8:
                return biomes_id["Drylands"], biomes_habit["Drylands"]
            else:
                return biomes_id["Jungle"], biomes_habit["Jungle"]
        elif 5 <= temp < 13:
            return biomes_id["Plains"], biomes_habit["Plains"]
        elif temp < 5:
            return biomes_id["Taiga"], biomes_habit["Taiga"]

    return biomes_id["Plains"], biomes_habit["Plains"]


def recalc_basic_biomes_chances(cell, biomes_id):
    arr = [0 for i in range(len(biomes_id))]
    arr[cell["biome"]] += 1
    for neighbor in cell["neighbors"]:
        if cells[neighbor]["biome"] == cell["biome"]:
            arr[cells[neighbor]["biome"]] += 0.6
        else:
            arr[cells[neighbor]["biome"]] += 0.4
    max_idx = 0
    for i in range(len(arr)):
        if arr[i] > arr[max_idx]:
            max_idx = i
    return max_idx


if __name__ == "__main__":
    with open("configs/biomes.yaml") as file:
        cfg = yaml.safe_load(file)
    biomes_id = {v: k for k, v in enumerate(cfg.keys())}
    # basic_chances = [i["basic_chance"] for i in cfg.values()]
    # colors = [i["color"] for i in cfg.values()]
    # biomes = list(range(len(basic_chances)))
    # img = Image.new("RGB", (8192, 4096))
    # draw = ImageDraw.Draw(img)
    # max_id = len(colors)
    # for i in range(len(data["pack"]["cells"])):
    #     color_id = random.choices(biomes, weights=basic_chances)[0]
    #     color = colors[color_id]
    #     ftr = data["pack"]["features"][data["pack"]["cells"][i]["f"]]
    #     if ftr["type"] == "ocean" or (
    #         ftr["type"] == "island" and ftr["group"] == "isle" and ftr["cells"] < 10
    #     ):
    #         color = (255, 255, 255)
    #     old_coord = geodata[i]["geometry"]["coordinates"][0]
    #     new_coord = []
    #     for coord in old_coord:
    #         new_coord.append(GeoToPixel(coord[0], coord[1]))
    #     draw.polygon(new_coord, fill=color, outline=(0, 0, 0))
    # img.save("images/biomess1.png", "PNG")


cells = []
for id in range(len(data["pack"]["cells"])):
    cell_data = data["pack"]["cells"][id]
    grid_data = data["grid"]["cells"][cell_data["g"]]
    geo_data = geodata[id]
    cell = dict()
    cell["id"] = cell_data["i"]
    x, y = xytopixel(*cell_data["p"])
    cell["x"] = x
    cell["y"] = y
    cell["vert_coords"] = [
        GeoToPixel(*geo) for geo in geo_data["geometry"]["coordinates"][0]
    ]
    cell["neighbors"] = cell_data["c"]
    cell["area"] = cell_data["area"]
    cell["height"] = geo_data["properties"]["height"]
    cell["temp"] = grid_data["temp"]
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
    cell["moisture"] = moisture
    cell_ftr = data["pack"]["features"][cell_data["f"]]

    cell["type"] = cell_ftr["type"]
    if cell_ftr["type"] == "island" and cell_ftr["group"] == "continent":
        cell["type"] = "continent"
    if (
        cell_ftr["type"] == "island"
        and cell_ftr["group"] == "isle"
        and cell_ftr["cells"] < min_isle_in_island
    ):
        cell["type"] = "ocean"
    cell["river"] = cell_data["r"]
    cell["habit"] = 0.5 + 0.5 * random.random()
    cells.append(cell)

# biome gen
# import numpy as np

# print(np.quantile(np.array([cell["height"] for cell in cells]), 0.8))

# basic_chances = [i["basic_chance"] for i in cfg.values()]
# biomes = list(range(len(basic_chances)))
# colors = [i["color"] for i in cfg.values()]
# for i in range(len(cells)):

#     cell = cells[i]
#     cell["biome"] = calc_basic_biomes_chances(
#         cell["height"], cell["temp"], cell["moisture"], biomes_id
#     )


# for _ in range(100):
#     for i in range(len(cells)):
#         # color_id = random.choices(biomes, weights=basic_chances)[0]
#         cell = cells[i]
#         cell["biome"] = recalc_basic_biomes_chances(cell, biomes_id)
# img = Image.new("RGB", (8192, 4096))
# draw = ImageDraw.Draw(img)
# max_id = len(colors)
# for i in range(len(cells)):
#     cell = cells[i]
#     color = colors[cell["biome"]]
#     if cell["type"] == "ocean" or cell["type"] == "lake":
#         color = (255, 255, 255)
#     draw.polygon(cell["vert_coords"], fill=color)  # , outline=(0, 0, 0))


# st = set()
# cnt = 0
# for crd in cells[1234]["vert_coords"]:
#     cnt += 1
#     st.add(crd)
# draw.polygon(cells[1234]["vert_coords"], fill="red")
# for neigh_id in cells[1234]["neighbors"]:
#     for crd in cells[neigh_id]["vert_coords"]:
#         cnt += 1
#         st.add(crd)
#     draw.polygon(cells[neigh_id]["vert_coords"], fill="red")
# img.save("images/biomess100.png", "PNG")


cells = {}
for id in range(len(data["pack"]["cells"])):
    cell_data = data["pack"]["cells"][id]
    grid_data = data["grid"]["cells"][cell_data["g"]]
    geo_data = geodata[id]
    cell = dict()
    cell["id"] = cell_data["i"]
    x, y = xytopixel(*cell_data["p"])
    cell["x"] = x
    cell["y"] = y
    cell["vert_coords"] = [
        GeoToPixel(*geo) for geo in geo_data["geometry"]["coordinates"][0]
    ]
    cell["neighbors"] = cell_data["c"]
    cell["area"] = cell_data["area"]
    cell["height"] = geo_data["properties"]["height"]
    cell["temp"] = grid_data["temp"]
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
    cell["moisture"] = moisture
    cell_ftr = data["pack"]["features"][cell_data["f"]]

    cell["type"] = cell_ftr["type"]
    if cell_ftr["type"] == "island" and cell_ftr["group"] == "continent":
        cell["type"] = "continent"
    if (
        cell_ftr["type"] == "island"
        and cell_ftr["group"] == "isle"
        and cell_ftr["cells"] < min_isle_in_island
    ):
        cell["type"] = "ocean"
    cell["river"] = cell_data["r"]
    cell["habit"] = 1  # 0.5 + 0.5 * random.random()
    cells[cell["id"]] = cell


land_cells = [cell for cell in cells.values() if cell["type"] != "ocean"]
burgs = []
print(len(land_cells))
img = Image.new("RGB", (8192, 4096))
draw = ImageDraw.Draw(img)
n_burgs = 3000
for _ in range(n_burgs):
    land_cells.sort(key=lambda x: x["habit"], reverse=True)
    cell = land_cells.pop(0)
    burgs.append(cell)
    for neighbor in cell["neighbors"]:
        cells[neighbor]["habit"] *= 0.5
    draw.polygon(cell["vert_coords"], fill="red")
land_cells.sort(key=lambda x: x["habit"], reverse=True)
print(land_cells[0]["habit"])
img.save("images/burgs1.png", "PNG")


import math
from collections import deque

import numpy as np

burgs = [b["id"] for b in burgs]
# scaling_factor = int((1 / (math.log2(n_burgs + 1))) * (len(cells) ** 0.5))
# print(scaling_factor)
arr = np.full(len(cells), fill_value=10000000.0, dtype="float")
arr_id = np.full(len(cells), fill_value=-1, dtype="int")
for id, start_id in enumerate(burgs):
    arr[start_id] = 0
    arr_id[start_id] = start_id
    visited = set([start_id])
    frontier = deque()
    frontier.append((cells[start_id], 0))
    while frontier:
        cur, val = frontier.popleft()
        # if val >= scaling_factor:
        #     continue
        for i in cur["neighbors"]:
            if i not in visited:
                val_add = (
                    (cells[start_id]["x"] - cells[i]["x"]) ** 2
                    + 2 * (cells[start_id]["y"] - cells[i]["y"]) ** 2
                ) ** 0.5
                # val_add = 1
                if cells[i]["type"] == "ocean":
                    val_add *= 3
                visited.add(i)

                if (val + val_add) < arr[i]:
                    frontier.append((cells[i], val + val_add))
                    arr[i] = val + val_add
                    arr_id[i] = start_id

from PIL import Image, ImageDraw

print(len(np.unique(arr_id)))
print(arr.max())
img = Image.new("RGB", (8192, 4096))
draw = ImageDraw.Draw(img)
mapping = {v: k for k, v in enumerate(np.unique(arr_id).tolist())}
max_id = len(mapping)
for i in range(len(geodata)):
    color = get_color(mapping[arr_id[i]], max_id + 1)

    if cells[i]["type"] == "ocean":
        color = (255, 255, 255)
    draw.polygon(cells[i]["vert_coords"], fill=color)  # , outline=(0, 0, 0))
img.save("images/bfsdist.png", "PNG")
