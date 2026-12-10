from abc import ABC, abstractmethod
from collections.abc import Sequence
import heapq

from parking_lot.domain.models import ParkingSlot


class SlotAllocationStrategy(ABC):
    """Contract for selecting and releasing parking slots."""

    @abstractmethod
    def initialize(self, slots: Sequence[ParkingSlot]) -> None:
        """Reset strategy state with the given available parking slots."""

    @abstractmethod
    def allocate_next(self) -> ParkingSlot | None:
        """Allocate and return the next preferred slot, or None if full."""

    @abstractmethod
    def release(self, slot: ParkingSlot) -> None:
        """Return a slot to the available pool."""


class NearestSlotAllocationStrategy(SlotAllocationStrategy):
    """Min-heap allocation ordered by (distance ASC, row ASC, col ASC)."""

    _heap: list[tuple[int, int, int, int]]
    _slots_by_id: dict[int, ParkingSlot]
    _available_ids: set[int]

    def __init__(self) -> None:
        self._heap = []
        self._slots_by_id = {}
        self._available_ids = set()

    def initialize(self, slots: Sequence[ParkingSlot]) -> None:
        """Initialize available slots and heapify in O(K)."""
        self._slots_by_id = {slot.slot_id: slot for slot in slots}
        self._available_ids = set(self._slots_by_id.keys())
        self._heap = [
            (slot.distance, slot.coordinate.row, slot.coordinate.col, slot.slot_id)
            for slot in slots
        ]
        heapq.heapify(self._heap)

    def allocate_next(self) -> ParkingSlot | None:
        """Pop and return the nearest available slot, or None if full."""
        if not self._heap:
            return None
        _, _, _, slot_id = heapq.heappop(self._heap)
        self._available_ids.remove(slot_id)
        return self._slots_by_id[slot_id]

    def release(self, slot: ParkingSlot) -> None:
        """Idempotently return a known slot to the available heap."""
        slot_id: int = slot.slot_id
        if slot_id not in self._slots_by_id or slot_id in self._available_ids:
            return
        self._available_ids.add(slot_id)
        heapq.heappush(
            self._heap,
            (slot.distance, slot.coordinate.row, slot.coordinate.col, slot_id),
        )
