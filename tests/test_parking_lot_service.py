from parking_lot.algorithm.distance_calculator import BfsSlotDistanceCalculator
from parking_lot.domain.models import Coordinate
from parking_lot.repository.parking_repository import InMemoryParkingRepository
from parking_lot.service.parking_lot_service import ParkingLotService
from parking_lot.strategy.allocation_strategy import NearestSlotAllocationStrategy


def _make_service() -> ParkingLotService:
    return ParkingLotService(
        distance_calculator=BfsSlotDistanceCalculator(),
        allocation_strategy=NearestSlotAllocationStrategy(),
        repository=InMemoryParkingRepository(),
    )


def test_commands_rejected_before_create_parking_lot() -> None:
    service = _make_service()

    assert service.park("REG-1", "White").error is not None
    assert service.leave(1, 1).error is not None
    assert service.status().error is not None
    assert service.registration_numbers_for_colour("White").error is not None
    assert service.slot_numbers_for_colour("White").error is not None
    assert service.slot_number_for_registration("REG-1").error is not None


def test_duplicate_registration_rejected_and_can_repark_after_leaving() -> None:
    service = _make_service()
    # (1,2) dist 1, (2,1) dist 1
    assert service.create_parking_lot(2, 2, ["EP", "P#"]).usable_slot_count == 2

    first = service.park("CAR-1", "Red")
    assert first.error is None
    assert first.allocated_slot is not None
    assert first.allocated_slot.coordinate == Coordinate(1, 2)

    dup = service.park("CAR-1", "Blue")
    assert dup.error is not None
    assert dup.allocated_slot is None

    # Second slot (2, 1) must still be available (not consumed by duplicate)
    second = service.park("CAR-2", "Blue")
    assert second.error is None
    assert second.allocated_slot is not None
    assert second.allocated_slot.coordinate == Coordinate(2, 1)

    # CAR-1 leaves and can re-park
    assert service.leave(1, 2).error is None
    repark = service.park("CAR-1", "Green")
    assert repark.error is None
    assert repark.allocated_slot is not None
    assert repark.allocated_slot.coordinate == Coordinate(1, 2)


def test_leave_edge_cases_and_double_leave_safety() -> None:
    service = _make_service()
    # (1,1)=E, (1,2)=., (1,3)=P (dist 2)
    # (2,1)=#, (2,2)=#, (2,3)=P (unreachable)
    lines = [
        "E.P",
        "##P",
    ]
    assert service.create_parking_lot(2, 3, lines).usable_slot_count == 1

    # Out of bounds, wall #, road ., entrance E, unreachable P, already free P
    assert service.leave(0, 1).error is not None
    assert service.leave(3, 1).error is not None
    assert service.leave(2, 1).error is not None  # wall '#'
    assert service.leave(1, 2).error is not None  # road '.'
    assert service.leave(1, 1).error is not None  # entrance 'E'
    assert service.leave(2, 3).error is not None  # unreachable 'P'
    assert service.leave(1, 3).error is not None  # already free 'P'

    # Park, leave, and double-leave
    assert service.park("CAR-1", "White").allocated_slot is not None
    assert service.leave(1, 3).error is None
    assert service.leave(1, 3).error is not None  # double leave rejected

    # Re-allocate once -> succeeds; second allocation -> full (no duplicate in heap)
    assert service.park("CAR-2", "Black").allocated_slot is not None
    full_res = service.park("CAR-3", "Red")
    assert full_res.is_full is True
    assert full_res.allocated_slot is None


def test_case_insensitive_colour_preserves_casing_and_cleans_bucket() -> None:
    service = _make_service()
    assert service.create_parking_lot(2, 3, ["E.P", "P.."]).usable_slot_count == 2

    service.park("R-1", "WhItE")  # allocated (2, 1) at distance 1
    service.park("R-2", "white")  # allocated (1, 3) at distance 2

    # Ordered strictly by (row, col): (1, 3) before (2, 1)
    assert service.registration_numbers_for_colour("WHITE").values == ["R-2", "R-1"]
    assert service.slot_numbers_for_colour("wHiTe").values == ["(1, 3)", "(2, 1)"]

    # Status preserves original casing in (row, col) order
    entries = service.status().entries
    assert [e.vehicle.colour for e in entries] == ["white", "WhItE"]

    # Vacate both white cars
    assert service.leave(2, 1).error is None
    assert service.leave(1, 3).error is None
    assert service.registration_numbers_for_colour("white").values == []
    assert service.slot_numbers_for_colour("WHITE").values == []


def test_status_empty_initially_and_after_all_leave_and_on_reset() -> None:
    service = _make_service()
    service.create_parking_lot(2, 2, ["EP", "P."])

    assert service.status().entries == []

    service.park("A-1", "Red")
    service.park("A-2", "Blue")
    assert len(service.status().entries) == 2

    # Leave all cars
    service.leave(1, 2)
    service.leave(2, 1)
    assert service.status().entries == []

    # Park again, then reset with create_parking_lot
    service.park("A-3", "Green")
    assert len(service.status().entries) == 1

    res = service.create_parking_lot(1, 2, ["EP"])
    assert res.usable_slot_count == 1
    assert service.status().entries == []
    assert service.slot_number_for_registration("A-3").slot is None


def test_query_ordering_is_row_col_not_distance_order() -> None:
    service = _make_service()
    # (1,4) has distance 3, (2,1) has distance 1 -> parked in order (2,1) then (1,4)
    lines = [
        "E..P",
        "P...",
    ]
    assert service.create_parking_lot(2, 4, lines).usable_slot_count == 2

    p1 = service.park("FAR-ROW1", "Silver")
    p2 = service.park("NEAR-ROW2", "Silver")
    # Wait: (2,1) is distance 1 so p1=(2,1), p2=(1,4)
    assert p1.allocated_slot is not None
    assert p1.allocated_slot.coordinate == Coordinate(2, 1)
    assert p2.allocated_slot is not None
    assert p2.allocated_slot.coordinate == Coordinate(1, 4)

    # Queries MUST be in (row, col) order: (1, 4) before (2, 1)
    assert service.slot_numbers_for_colour("silver").values == ["(1, 4)", "(2, 1)"]
    assert service.registration_numbers_for_colour("silver").values == [
        "NEAR-ROW2",
        "FAR-ROW1",
    ]
    assert [e.slot.coordinate for e in service.status().entries] == [
        Coordinate(1, 4),
        Coordinate(2, 1),
    ]
