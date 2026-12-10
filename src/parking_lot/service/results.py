from dataclasses import dataclass

from parking_lot.domain.models import ParkingSlot, Vehicle


@dataclass(frozen=True, slots=True)
class CreateLotResult:
    """Result of creating or resetting a parking lot."""

    usable_slot_count: int
    error: str | None = None


@dataclass(frozen=True, slots=True)
class ParkResult:
    """Result of parking a vehicle."""

    allocated_slot: ParkingSlot | None = None
    is_full: bool = False
    error: str | None = None


@dataclass(frozen=True, slots=True)
class LeaveResult:
    """Result of vacating a parking slot."""

    freed_slot: ParkingSlot | None = None
    error: str | None = None


@dataclass(frozen=True, slots=True)
class StatusEntry:
    """Single occupied slot entry for status reporting."""

    slot: ParkingSlot
    vehicle: Vehicle


@dataclass(frozen=True, slots=True)
class StatusResult:
    """Result of querying current parking lot occupancy."""

    entries: list[StatusEntry]
    error: str | None = None


@dataclass(frozen=True, slots=True)
class LookupResult:
    """Result of querying a list of registration numbers or slot coordinates."""

    values: list[str]
    error: str | None = None


@dataclass(frozen=True, slots=True)
class SlotLookupResult:
    """Result of looking up a single slot by registration number."""

    slot: ParkingSlot | None = None
    error: str | None = None
