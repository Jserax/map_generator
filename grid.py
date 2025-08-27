import math
import random
from typing import Any, Dict, List, Optional, Tuple

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw
from scipy.spatial import Voronoi
from shapely.geometry import Polygon
from tqdm.auto import tqdm


def set_global_seed(seed: int) -> None:
    """Set global random seed for all libraries"""
    random.seed(seed)  # Python random
    np.random.seed(seed)  # NumPy legac


def get_jittered_grid(
    width: int, height: int, spacing: float, jittering_strength: float = 1.0
) -> np.ndarray[np.float32]:
    """Get points on a regular square grid and jitter them"""
    radius = spacing / 2  # square radius
    jittering = radius * 0.9  # max deviation

    x_range = np.arange(radius, width, spacing)
    y_range = np.arange(radius, height, spacing)

    x_grid, y_grid = np.meshgrid(x_range, y_range)
    x_jitter = np.random.uniform(-jittering, jittering, x_grid.shape)
    y_jitter = np.random.uniform(-jittering, jittering, y_grid.shape)

    x_jittered = np.clip(np.round(x_grid + jittering_strength * x_jitter, 2), 0, width)
    y_jittered = np.clip(np.round(y_grid + jittering_strength * y_jitter, 2), 0, height)

    points = np.column_stack((x_jittered.ravel(), y_jittered.ravel()))

    return points


def get_boundary_points(
    width: int, height: int, spacing: float
) -> np.ndarray[np.float32]:
    offset = round(spacing * 2, 0)
    b_spacing = spacing * math.sqrt(2)
    number_x = math.ceil(width / b_spacing)
    number_y = math.ceil(height / b_spacing)
    x_points = np.linspace(-offset, width + offset, number_x)
    y_points = np.linspace(-offset, height + offset, number_y)
    edge_bot = np.column_stack((x_points, np.full_like(x_points, -offset)))
    edge_top = np.column_stack((x_points, np.full_like(x_points, height + offset)))
    edge_left = np.column_stack((np.full_like(y_points, -offset), y_points))[1:-1]
    edge_right = np.column_stack((np.full_like(y_points, width + offset), y_points))[
        1:-1
    ]
    points = np.vstack((edge_bot, edge_top, edge_left, edge_right))

    return points


def place_points(
    width: int, height: int, num_cells: int, jittering_strength: float
) -> Tuple[float, np.ndarray[np.float32], np.ndarray[np.float32], int, int]:
    spacing = round(math.sqrt((width * height) / num_cells), 2)
    boundary_points = get_boundary_points(width, height, spacing)
    jittering_points = get_jittered_grid(
        width, height, spacing, jittering_strength=jittering_strength
    )
    cells_x = math.floor((width + 0.5 * spacing - 1e-10) / spacing)
    cells_y = math.floor((height + 0.5 * spacing - 1e-10) / spacing)
    return spacing, boundary_points, jittering_points, cells_x, cells_y


def calculate_voronoi(
    boundary_points: np.ndarray[np.float32],
    jittering_points: np.ndarray[np.float32],
    width: int,
    height: int,
    vertices_as_centroid: bool = False,
    fix_centroids: bool = True,
) -> tuple[list[dict], list[dict]]:
    points = np.vstack((boundary_points, jittering_points))
    vor = Voronoi(points)
    cells = list()
    vertices = list()
    ridge_vertices = np.asarray(vor.ridge_vertices)
    v_c = dict()

    def polygon_centroid_shapely(vertices) -> Tuple[float]:
        polygon = Polygon(vertices)
        return list(polygon.centroid.coords)[0]

    for idx in tqdm(range(len(vor.points))):
        i = idx
        p = np.round(vor.points[idx], 2).tolist()
        c = np.hstack(
            (
                vor.ridge_points[vor.ridge_points[:, 0] == idx][:, 1],
                vor.ridge_points[vor.ridge_points[:, 1] == idx][:, 0],
            )
        ).tolist()
        temp_v = np.asarray(vor.regions[vor.point_region[idx]])
        v = temp_v[temp_v != -1].tolist()
        b = True if idx < boundary_points.shape[0] else False
        color = (255, 255, 255)
        h = 0
        cells.append({"i": i, "p": p, "c": c, "v": v, "b": b, "color": color, "h": h})
        for vert_idx in v:
            if vert_idx != -1:
                vv = v_c.get(vert_idx, list())
                vv.append(idx)
                v_c[vert_idx] = vv

    for idx in tqdm(range(len(vor.vertices))):
        i = idx
        c = v_c[idx]
        temp_v = np.hstack(
            (
                ridge_vertices[ridge_vertices[:, 0] == idx][:, 1],
                ridge_vertices[ridge_vertices[:, 1] == idx][:, 0],
            )
        )
        v = temp_v[temp_v != -1].tolist()
        if vertices_as_centroid:
            p = np.round(
                np.asarray([cells[i]["p"] for i in c]).mean(axis=0), 2
            ).tolist()
        else:
            p = np.round(vor.vertices[idx], 2).tolist()
        gt = p[0] >= (width - 10)
        lt = p[0] <= 10
        p[0] = (1 - lt) * (1 - gt) * p[0] + gt * width
        gt = p[1] >= (height - 10)
        lt = p[1] <= 10
        p[1] = (1 - lt) * (1 - gt) * p[1] + gt * height
        vertices.append({"i": i, "p": p, "c": c, "v": v})

    if fix_centroids:
        for cell in tqdm(cells):
            v = cell["v"]
            v_coords = [vertices[i]["p"] for i in v]
            if len(v_coords) >= 3:
                p = np.round(polygon_centroid_shapely(v_coords), 2).tolist()
            else:
                p = np.round(np.mean(v_coords, axis=0), 2).tolist()
            cell.update({"p": p})
    return cells, vertices


def remove_border_cells(cells: list[dict], vertices: list[dict]) -> list[dict]:
    idx = 0
    for cell in cells:
        if not cell["b"]:
            cell["i"] = idx
            idx += 1
        else:
            curr_idx = cell["i"]
            for neighbor_cell_idx in cell["c"]:
                neighbor_cell = cells[neighbor_cell_idx]
                neighbor_cell["c"] = [c for c in neighbor_cell["c"] if c != curr_idx]
            for neighbor_vert_idx in cell["v"]:
                neighbor_vert = vertices[neighbor_vert_idx]
                neighbor_vert["c"] = [c for c in neighbor_vert["c"] if c != curr_idx]
    cells = [cell for cell in cells if not cell["b"]]
    return cells


def generate_grid(
    width: int,
    height: int,
    num_cells: int,
    vertices_as_centroid: bool = False,
    fix_centroids: bool = True,
    jittering_strength: float = 1.0,
    remove_borders: bool = True,
) -> tuple[list[dict], list[dict]]:
    spacing, boundary_points, jittering_points, cells_x, cells_y = place_points(
        width, height, num_cells, jittering_strength
    )
    cells, vertices = calculate_voronoi(
        boundary_points,
        jittering_points,
        width,
        height,
        vertices_as_centroid,
        fix_centroids,
    )
    if remove_borders:
        cells = remove_border_cells(cells, vertices)
    return cells, vertices, cells_x, cells_y, spacing


def plot_grid(
    cells: list[dict], vertices: list[dict], width: int, height: int, offset: int = 50
):
    img = Image.new(
        "RGB", (width + 2 * offset, height + 2 * offset), color=(255, 255, 255)
    )
    draw = ImageDraw.Draw(img)
    for idx, cell in enumerate(cells):
        # if cell["b"]:
        #     continue
        poly_coords = [
            (vertices[i]["p"][0] + offset, vertices[i]["p"][1] + offset)
            for i in cell["v"]
        ]
        point_coords = (cell["p"][0] + offset, cell["p"][1] + offset)
        draw.polygon(
            poly_coords,
            fill=cell["h"],
            outline=(0, 0, 0),
            width=1,
        )
        draw.circle(point_coords, radius=2, fill="red")
    return img


def plot_heightmap(
    cells: list[dict], vertices: list[dict], width: int, height: int, offset: int = 50
):
    img = Image.new("L", (width + 2 * offset, height + 2 * offset), color=(0))
    draw = ImageDraw.Draw(img)
    for idx, cell in enumerate(cells):
        # if cell["b"]:
        #     continue
        poly_coords = [
            (vertices[i]["p"][0] + offset, vertices[i]["p"][1] + offset)
            for i in cell["v"]
        ]
        draw.polygon(
            poly_coords,
            fill=int(cell["h"] / 100 * 255),
            outline=0,
            width=1,
        )
    return img


def heightmap_to_cells(cells, img, range: int = 20):
    for cell in tqdm(list(filter(lambda x: not x["b"], cells))):
        x, y = cell["p"]
        x1 = int(min(max(x - range / 2, 0), width))
        x2 = int(min(max(x + range / 2, 0), width)) + 1
        y1 = int(min(max(y - range / 2 * height / width, 0), height))
        y2 = int(min(max(y + range / 2 * height / width, 0), height)) + 1
        tt = img[y1:y2, x1:x2].astype("float32")
        tt = tt / 255.0
        tt = np.where(tt < 0.2, tt, 0.2 + (tt - 0.2) ** 0.8)
        tt = np.clip(np.floor(tt.mean() * 100), 0, 100)
        cell["h"] = int(tt.item())


set_global_seed(42)

width = 2048
height = 1024
num_cells = 10_000

cells, vertices, cells_x, cells_y, spacing = generate_grid(
    width,
    height,
    num_cells,
    vertices_as_centroid=False,
    fix_centroids=True,
    jittering_strength=1.0,
)

# grid_img.save("grid.jpg", format="jpeg")
