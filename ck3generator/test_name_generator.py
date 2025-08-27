import random

import yaml
from PIL import Image, ImageDraw

from modules import Map, NameGenerator
from modules.provinces import pregenerate_provinces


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


def get_color(id: int, max_id: int) -> tuple[int, int, int]:
    assert 0 <= id < max_id
    color = (256 * 256 * 256) // max_id * id
    r = (color & 0x0000FF) >> 0
    g = (color & 0x00FF00) >> 8
    b = (color & 0xFF0000) >> 16
    return r, g, b


if __name__ == "__main__":
    # with open("configs/namebases.yaml") as file:
    #     cfg = yaml.safe_load(file)

    # ng = NameGenerator(**cfg)
    # ng.fit()
    # for _ in range(5):
    #     print(ng.generate("Nordic"))
    # for _ in range(5):
    #     print(ng.generate("English"))
    with open("configs/biomes.yaml") as file:
        cfg = yaml.safe_load(file)
    biomes_id = {v: k for k, v in enumerate(cfg.keys())}
    biomes_habit = {v: cfg[v]["habitability"] for v in biomes_id.keys()}
    map = Map(
        "Senia Cells 2024-11-01-12-41.geojson", "Senia Full 2024-11-01-12-41.json"
    )
    for cell in map.cells.values():
        biome, habit = calc_basic_biomes_chances(
            cell.height, cell.temp, cell.moisture, biomes_id, biomes_habit
        )
        cell.habit = (habit**0.5) * (0.9 + random.random() * 0.2)
        cell.biome = biome

    print(len(map.cells))
    provinces, start_cells = map._build_provinces(2400)
    img = Image.new("RGB", (8192, 4096))
    draw = ImageDraw.Draw(img)
    max_id = len(provinces) + 1
    cnt = 1
    for province, cells in enumerate(provinces.values()):
        if len(cells) < 3:
            cnt += 1
        for cell in cells:
            color = (
                get_color(province, max_id)
                if (cell.feature_type != "lake" and cell.feature_type != "ocean")
                else "white"
            )
            draw.polygon(
                cell.vert_coords,
                fill=color,
                outline=(0, 0, 0),
            )
    for start_cell in start_cells:
        draw.rectangle(
            [
                (start_cell.x - 5, start_cell.y - 5),
                (start_cell.x + 5, start_cell.y + 5),
            ],
            fill="red",
        )
    print(cnt)
    img.save("provinces1.png")
