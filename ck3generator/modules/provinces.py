from collections import OrderedDict
from typing import Any, Dict, List


def pregenerate_provinces(
    cells: Dict[str, Any], num_provinces: int = 1000
) -> List[Any]:
    target_cells = OrderedDict(
        [
            (cell.id, cell)
            for cell in cells.values()
            if (cell.feature_type == "continent" or cell.feature_type == "island")
        ]
    )
    provinces_start = []
    for _ in range(num_provinces):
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
                    target_cells[neighbor].habit *= 0.5
                for neighbor in cells[neighbor].neighbors:
                    if neighbor not in curr_visited:
                        curr_visited.add(neighbor)
                        if neighbor in target_cells:
                            target_cells[neighbor].habit *= 0.75
    return provinces_start
