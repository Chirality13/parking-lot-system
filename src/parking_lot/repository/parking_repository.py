from abc import ABC, abstractmethod
from collections.abc import Sequence

from parking_lot.datastructures.sorted_int_set import (
    ChunkedColourIndex,
    ChunkedSortedIntSet,
)
from parking_lot.domain.models import ParkingSlot, Vehicle


class ParkingRepository(ABC):
    """Contract for storing and querying parking slot occupancy."""

    @abstractmethod
    def reset(
        self, rows: int, cols: int, usable_slots: Sequence[ParkingSlot]
    ) -> None:
        """Reset repository state for a new parking lot grid."""

    @abstractmethod
    def get_slot(self, row: int, col: int) -> ParkingSlot | None:
        """Return usable ParkingSlot at 1-indexed (row, col), or None."""

    @abstractmethod
    def is_occupied(self, slot_id: int) -> bool:
        """Return True if slot_id currently holds a vehicle."""

    @abstractmethod
    def park_vehicle(self, slot: ParkingSlot, vehicle: Vehicle) -> None:
        """Record vehicle as occupying slot across all indices."""

    @abstractmethod
    def vacate_slot(self, slot_id: int) -> ParkingSlot | None:
        """Remove vehicle from slot_id and return freed ParkingSlot or None."""

    @abstractmethod
    def find_slot_by_registration(
        self, registration_number: str
    ) -> ParkingSlot | None:
        """Return the slot occupied by registration_number, or None."""

    @abstractmethod
    def get_occupied_entries(self) -> list[tuple[ParkingSlot, Vehicle]]:
        """Return occupied (slot, vehicle) pairs in (row, col) order."""

    @abstractmethod
    def get_slots_by_colour(self, colour: str) -> list[ParkingSlot]:
        """Return occupied slots for colour (case-insensitive) in (row, col) order."""

    @abstractmethod
    def get_vehicles_by_colour(self, colour: str) -> list[Vehicle]:
        """Return vehicles for colour (case-insensitive) in (row, col) order."""

    def get_registration_numbers_by_colour(self, colour: str) -> list[str]:
        """Return registration numbers for colour (case-insensitive) in (row, col) order."""
        return [v.registration_number for v in self.get_vehicles_by_colour(colour)]

    def get_formatted_slots_by_colour(self, colour: str) -> list[str]:
        """Return formatted slot coordinates for colour (case-insensitive) in (row, col) order."""
        return [s.coordinate.format() for s in self.get_slots_by_colour(colour)]


class InMemoryParkingRepository(ParkingRepository):
    """In-memory repository backed by flat grid lookup and ChunkedSortedIntSet."""

    _rows: int
    _cols: int
    _slot_grid: list[ParkingSlot | None]
    _occupied_vehicles: dict[int, Vehicle]
    _occupied_order: ChunkedSortedIntSet
    _reg_to_slot_id: dict[str, int]
    _colour_to_slot_ids: dict[str, ChunkedColourIndex]
    _coord_str_by_slot_id: dict[int, str]
    _reg_colour_cache: dict[str, list[str]]
    _slot_colour_cache: dict[str, list[str]]

    def __init__(self) -> None:
        self._rows = 0
        self._cols = 0
        self._slot_grid = []
        self._occupied_vehicles = {}
        self._occupied_order = ChunkedSortedIntSet()
        self._reg_to_slot_id = {}
        self._colour_to_slot_ids = {}
        self._coord_str_by_slot_id = {}
        self._reg_colour_cache = {}
        self._slot_colour_cache = {}

    def reset(
        self, rows: int, cols: int, usable_slots: Sequence[ParkingSlot]
    ) -> None:
        """Reset all structures for a new grid of dimensions (rows, cols)."""
        self._rows = rows
        self._cols = cols
        self._slot_grid = [None] * (rows * cols)
        for slot in usable_slots:
            self._slot_grid[slot.slot_id] = slot
        self._occupied_vehicles.clear()
        self._occupied_order.clear()
        self._reg_to_slot_id.clear()
        self._colour_to_slot_ids.clear()
        self._coord_str_by_slot_id.clear()
        self._reg_colour_cache.clear()
        self._slot_colour_cache.clear()

    def get_slot(self, row: int, col: int) -> ParkingSlot | None:
        """O(1) lookup for a usable slot at 1-indexed (row, col)."""
        if row < 1 or row > self._rows or col < 1 or col > self._cols:
            return None
        return self._slot_grid[(row - 1) * self._cols + (col - 1)]

    def is_occupied(self, slot_id: int) -> bool:
        """Return True if slot_id is currently occupied."""
        return slot_id in self._occupied_vehicles

    def park_vehicle(self, slot: ParkingSlot, vehicle: Vehicle) -> None:
        """Atomically record vehicle occupancy across all indices."""
        slot_id: int = slot.slot_id
        self._occupied_vehicles[slot_id] = vehicle
        self._occupied_order.add(slot_id)
        self._reg_to_slot_id[vehicle.registration_number] = slot_id
        slot_str: str | None = self._coord_str_by_slot_id.get(slot_id)
        if slot_str is None:
            slot_str = slot.coordinate.format()
            self._coord_str_by_slot_id[slot_id] = slot_str

        colour_key: str = vehicle.colour.lower()
        bucket: ChunkedColourIndex | None = self._colour_to_slot_ids.get(colour_key)
        if bucket is None:
            bucket = ChunkedColourIndex()
            self._colour_to_slot_ids[colour_key] = bucket
        bucket.add(slot_id, vehicle.registration_number, slot_str)
        self._reg_colour_cache.pop(colour_key, None)
        self._slot_colour_cache.pop(colour_key, None)

    def vacate_slot(self, slot_id: int) -> ParkingSlot | None:
        """Atomically remove vehicle from slot_id and clean empty colour buckets."""
        vehicle: Vehicle | None = self._occupied_vehicles.pop(slot_id, None)
        if vehicle is None:
            return None

        self._occupied_order.discard(slot_id)
        self._reg_to_slot_id.pop(vehicle.registration_number, None)

        colour_key: str = vehicle.colour.lower()
        bucket: ChunkedColourIndex | None = self._colour_to_slot_ids.get(colour_key)
        if bucket is not None:
            bucket.discard(slot_id)
            if not bucket:
                del self._colour_to_slot_ids[colour_key]
        self._reg_colour_cache.pop(colour_key, None)
        self._slot_colour_cache.pop(colour_key, None)

        return self._slot_grid[slot_id]

    def find_slot_by_registration(
        self, registration_number: str
    ) -> ParkingSlot | None:
        """O(1) lookup of occupied slot by exact registration number."""
        slot_id: int | None = self._reg_to_slot_id.get(registration_number)
        if slot_id is None:
            return None
        return self._slot_grid[slot_id]

    def get_occupied_entries(self) -> list[tuple[ParkingSlot, Vehicle]]:
        """Return all occupied (slot, vehicle) pairs ordered by (row, col)."""
        entries: list[tuple[ParkingSlot, Vehicle]] = []
        for slot_id in self._occupied_order:
            slot: ParkingSlot | None = self._slot_grid[slot_id]
            if slot is not None:
                entries.append((slot, self._occupied_vehicles[slot_id]))
        return entries

    def get_slots_by_colour(self, colour: str) -> list[ParkingSlot]:
        """Return occupied slots matching colour (case-insensitive) in (row, col) order."""
        bucket: ChunkedColourIndex | None = self._colour_to_slot_ids.get(
            colour.lower()
        )
        if bucket is None:
            return []
        return list(map(self._slot_grid.__getitem__, bucket))  # type: ignore[arg-type]

    def get_vehicles_by_colour(self, colour: str) -> list[Vehicle]:
        """Return vehicles matching colour (case-insensitive) in (row, col) order."""
        bucket: ChunkedColourIndex | None = self._colour_to_slot_ids.get(
            colour.lower()
        )
        if bucket is None:
            return []
        return list(map(self._occupied_vehicles.__getitem__, bucket))

    def get_registration_numbers_by_colour(self, colour: str) -> list[str]:
        """Return registration numbers for colour (case-insensitive) in (row, col) order."""
        colour_key: str = colour.lower()
        cached: list[str] | None = self._reg_colour_cache.get(colour_key)
        if cached is not None:
            return cached
        bucket: ChunkedColourIndex | None = self._colour_to_slot_ids.get(colour_key)
        if bucket is None:
            return []
        result: list[str] = bucket.get_registrations()
        self._reg_colour_cache[colour_key] = result
        return result

    def get_formatted_slots_by_colour(self, colour: str) -> list[str]:
        """Return formatted slot coordinates for colour (case-insensitive) in (row, col) order."""
        colour_key: str = colour.lower()
        cached: list[str] | None = self._slot_colour_cache.get(colour_key)
        if cached is not None:
            return cached
        bucket: ChunkedColourIndex | None = self._colour_to_slot_ids.get(colour_key)
        if bucket is None:
            return []
        result: list[str] = bucket.get_slot_strings()
        self._slot_colour_cache[colour_key] = result
        return result
