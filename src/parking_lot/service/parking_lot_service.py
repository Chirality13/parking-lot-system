from collections.abc import Sequence

from parking_lot.algorithm.distance_calculator import SlotDistanceCalculator
from parking_lot.domain.models import GridMap, ParkingSlot, Vehicle
from parking_lot.repository.parking_repository import ParkingRepository
from parking_lot.service.results import (
    CreateLotResult,
    LeaveResult,
    LookupResult,
    ParkResult,
    SlotLookupResult,
    StatusEntry,
    StatusResult,
)
from parking_lot.strategy.allocation_strategy import SlotAllocationStrategy

_NOT_CREATED_ERROR: str = "Parking lot has not been created"


class ParkingLotService:
    """Application service coordinating parking lot operations via injected interfaces."""

    _distance_calculator: SlotDistanceCalculator
    _allocation_strategy: SlotAllocationStrategy
    _repository: ParkingRepository
    _initialized: bool

    def __init__(
        self,
        distance_calculator: SlotDistanceCalculator,
        allocation_strategy: SlotAllocationStrategy,
        repository: ParkingRepository,
    ) -> None:
        self._distance_calculator = distance_calculator
        self._allocation_strategy = allocation_strategy
        self._repository = repository
        self._initialized = False

    def create_parking_lot(
        self, rows: int, cols: int, lines: Sequence[str]
    ) -> CreateLotResult:
        """Create or replace the parking lot from grid dimensions and map lines."""
        try:
            grid: GridMap = GridMap.from_lines(rows, cols, lines)
            usable_slots: list[ParkingSlot] = (
                self._distance_calculator.compute_usable_slots(grid)
            )
        except ValueError as exc:
            return CreateLotResult(usable_slot_count=0, error=str(exc))

        self._repository.reset(rows, cols, usable_slots)
        self._allocation_strategy.initialize(usable_slots)
        self._initialized = True
        return CreateLotResult(usable_slot_count=len(usable_slots))

    def park(self, registration_number: str, colour: str) -> ParkResult:
        """Allocate the nearest available slot and park the vehicle."""
        if not self._initialized:
            return ParkResult(error=_NOT_CREATED_ERROR)

        if self._repository.find_slot_by_registration(registration_number) is not None:
            return ParkResult(
                error=f"Vehicle {registration_number} is already parked"
            )

        slot: ParkingSlot | None = self._allocation_strategy.allocate_next()
        if slot is None:
            return ParkResult(is_full=True)

        vehicle = Vehicle(registration_number=registration_number, colour=colour)
        self._repository.park_vehicle(slot, vehicle)
        return ParkResult(allocated_slot=slot)

    def leave(self, row: int, col: int) -> LeaveResult:
        """Vacate the slot at 1-indexed (row, col) and return it to the free pool."""
        if not self._initialized:
            return LeaveResult(error=_NOT_CREATED_ERROR)

        slot: ParkingSlot | None = self._repository.get_slot(row, col)
        if slot is None:
            return LeaveResult(
                error=f"Slot ({row}, {col}) is not a valid usable parking slot"
            )

        if not self._repository.is_occupied(slot.slot_id):
            return LeaveResult(error=f"Slot ({row}, {col}) is already free")

        self._repository.vacate_slot(slot.slot_id)
        self._allocation_strategy.release(slot)
        return LeaveResult(freed_slot=slot)

    def status(self) -> StatusResult:
        """Return all currently occupied slots and vehicles in (row, col) order."""
        if not self._initialized:
            return StatusResult(entries=[], error=_NOT_CREATED_ERROR)

        entries: list[StatusEntry] = [
            StatusEntry(slot=slot, vehicle=vehicle)
            for slot, vehicle in self._repository.get_occupied_entries()
        ]
        return StatusResult(entries=entries)

    def registration_numbers_for_colour(self, colour: str) -> LookupResult:
        """Return registration numbers for vehicles of colour in (row, col) order."""
        if not self._initialized:
            return LookupResult(values=[], error=_NOT_CREATED_ERROR)

        vehicles: list[Vehicle] = self._repository.get_vehicles_by_colour(colour)
        return LookupResult(values=[v.registration_number for v in vehicles])

    def slot_numbers_for_colour(self, colour: str) -> LookupResult:
        """Return formatted slot coordinates for vehicles of colour in (row, col) order."""
        if not self._initialized:
            return LookupResult(values=[], error=_NOT_CREATED_ERROR)

        slots: list[ParkingSlot] = self._repository.get_slots_by_colour(colour)
        return LookupResult(values=[s.coordinate.format() for s in slots])

    def slot_number_for_registration(
        self, registration_number: str
    ) -> SlotLookupResult:
        """Return the slot occupied by registration_number, if any."""
        if not self._initialized:
            return SlotLookupResult(error=_NOT_CREATED_ERROR)

        slot: ParkingSlot | None = self._repository.find_slot_by_registration(
            registration_number
        )
        return SlotLookupResult(slot=slot)
