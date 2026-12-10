from abc import ABC, abstractmethod
from collections import deque

from parking_lot.domain.models import Coordinate, GridMap, ParkingSlot


class SlotDistanceCalculator(ABC):
    """Contract for computing usable parking slots and their distances."""

    @abstractmethod
    def compute_usable_slots(self, grid: GridMap) -> list[ParkingSlot]:
        """Compute all reachable parking slots and their distances from the entrance."""


class BfsSlotDistanceCalculator(SlotDistanceCalculator):
    """Breadth-first search slot distance calculator using flat packed cell IDs."""

    def compute_usable_slots(self, grid: GridMap) -> list[ParkingSlot]:
        """Run 4-directional BFS on road cells and return reachable 'P' slots."""
        rows: int = grid.rows
        cols: int = grid.cols
        cells: bytes = grid.cells.encode("ascii")
        total: int = rows * cols

        ROAD: int = 46  # ord('.')
        SLOT: int = 80  # ord('P')
        ENTRANCE: bytes = b"E"

        start_id: int = cells.find(ENTRANCE)
        if start_id == -1:
            raise ValueError("Grid must contain an entrance 'E'.")
        if cells.find(ENTRANCE, start_id + 1) != -1:
            raise ValueError("Grid must contain exactly one entrance 'E'.")

        dist: list[int] = [-1] * total
        dist[start_id] = 0
        queue: deque[int] = deque([start_id])
        append = queue.append
        popleft = queue.popleft
        found_slots: list[tuple[int, int]] = []
        append_found = found_slots.append

        while queue:
            curr: int = popleft()
            nd: int = dist[curr] + 1
            col: int = curr % cols

            if curr >= cols:
                nxt: int = curr - cols
                if dist[nxt] == -1:
                    cell: int = cells[nxt]
                    if cell == ROAD:
                        dist[nxt] = nd
                        append(nxt)
                    elif cell == SLOT:
                        dist[nxt] = nd
                        append_found((nxt, nd))

            if curr + cols < total:
                nxt = curr + cols
                if dist[nxt] == -1:
                    cell = cells[nxt]
                    if cell == ROAD:
                        dist[nxt] = nd
                        append(nxt)
                    elif cell == SLOT:
                        dist[nxt] = nd
                        append_found((nxt, nd))

            if col > 0:
                nxt = curr - 1
                if dist[nxt] == -1:
                    cell = cells[nxt]
                    if cell == ROAD:
                        dist[nxt] = nd
                        append(nxt)
                    elif cell == SLOT:
                        dist[nxt] = nd
                        append_found((nxt, nd))

            if col + 1 < cols:
                nxt = curr + 1
                if dist[nxt] == -1:
                    cell = cells[nxt]
                    if cell == ROAD:
                        dist[nxt] = nd
                        append(nxt)
                    elif cell == SLOT:
                        dist[nxt] = nd
                        append_found((nxt, nd))

        found_slots.sort()
        coord_cls = Coordinate
        slot_cls = ParkingSlot
        return [
            slot_cls(
                slot_id=idx,
                coordinate=coord_cls(row=r + 1, col=c + 1),
                distance=d,
            )
            for idx, d in found_slots
            for r, c in (divmod(idx, cols),)
        ]
