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
        cells: str = grid.cells
        total: int = rows * cols

        start_id: int = cells.find("E")
        if start_id == -1:
            raise ValueError("Grid must contain an entrance 'E'.")
        if cells.find("E", start_id + 1) != -1:
            raise ValueError("Grid must contain exactly one entrance 'E'.")

        dist: list[int] = [-1] * total
        dist[start_id] = 0
        queue: deque[int] = deque([start_id])

        while queue:
            curr: int = queue.popleft()
            next_dist: int = dist[curr] + 1
            col: int = curr % cols

            if curr >= cols:
                nxt: int = curr - cols
                if dist[nxt] == -1 and cells[nxt] == ".":
                    dist[nxt] = next_dist
                    queue.append(nxt)

            if curr + cols < total:
                nxt = curr + cols
                if dist[nxt] == -1 and cells[nxt] == ".":
                    dist[nxt] = next_dist
                    queue.append(nxt)

            if col > 0:
                nxt = curr - 1
                if dist[nxt] == -1 and cells[nxt] == ".":
                    dist[nxt] = next_dist
                    queue.append(nxt)

            if col + 1 < cols:
                nxt = curr + 1
                if dist[nxt] == -1 and cells[nxt] == ".":
                    dist[nxt] = next_dist
                    queue.append(nxt)

        usable_slots: list[ParkingSlot] = []
        for idx in range(total):
            if cells[idx] != "P":
                continue

            min_dist: int = -1
            if idx >= cols:
                d_nbr: int = dist[idx - cols]
                if d_nbr >= 0 and (min_dist == -1 or d_nbr < min_dist):
                    min_dist = d_nbr

            if idx + cols < total:
                d_nbr = dist[idx + cols]
                if d_nbr >= 0 and (min_dist == -1 or d_nbr < min_dist):
                    min_dist = d_nbr

            col = idx % cols
            if col > 0:
                d_nbr = dist[idx - 1]
                if d_nbr >= 0 and (min_dist == -1 or d_nbr < min_dist):
                    min_dist = d_nbr

            if col + 1 < cols:
                d_nbr = dist[idx + 1]
                if d_nbr >= 0 and (min_dist == -1 or d_nbr < min_dist):
                    min_dist = d_nbr

            if min_dist >= 0:
                usable_slots.append(
                    ParkingSlot(
                        slot_id=idx,
                        coordinate=Coordinate(row=idx // cols + 1, col=col + 1),
                        distance=min_dist + 1,
                    )
                )

        return usable_slots
