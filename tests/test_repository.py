from parking_lot.domain.models import Coordinate, ParkingSlot, Vehicle
from parking_lot.repository.parking_repository import InMemoryParkingRepository
from parking_lot.strategy.allocation_strategy import NearestSlotAllocationStrategy


def _make_slot(row: int, col: int, cols: int, distance: int) -> ParkingSlot:
    return ParkingSlot(
        slot_id=(row - 1) * cols + (col - 1),
        coordinate=Coordinate(row=row, col=col),
        distance=distance,
    )


def test_repository_coordinate_lookup() -> None:
    repo = InMemoryParkingRepository()
    slot_a = _make_slot(1, 2, cols=3, distance=1)
    slot_b = _make_slot(2, 3, cols=3, distance=3)
    repo.reset(rows=2, cols=3, usable_slots=[slot_a, slot_b])

    assert repo.get_slot(1, 2) == slot_a
    assert repo.get_slot(2, 3) == slot_b
    # Wall or unreachable P (not in usable_slots)
    assert repo.get_slot(1, 1) is None
    assert repo.get_slot(2, 1) is None
    # Out-of-bounds
    assert repo.get_slot(0, 1) is None
    assert repo.get_slot(1, 0) is None
    assert repo.get_slot(3, 1) is None
    assert repo.get_slot(1, 4) is None


def test_repository_park_vacate_and_queries_stay_synchronized() -> None:
    repo = InMemoryParkingRepository()
    s1 = _make_slot(2, 3, cols=4, distance=1)
    s2 = _make_slot(1, 2, cols=4, distance=5)
    s3 = _make_slot(1, 4, cols=4, distance=2)
    repo.reset(rows=2, cols=4, usable_slots=[s1, s2, s3])

    v1 = Vehicle("REG-1", "White")
    v2 = Vehicle("REG-2", "white")
    v3 = Vehicle("REG-3", "Black")

    # Park in non-(row, col) order
    repo.park_vehicle(s1, v1)
    repo.park_vehicle(s2, v2)
    repo.park_vehicle(s3, v3)

    assert repo.is_occupied(s1.slot_id)
    assert repo.find_slot_by_registration("REG-2") == s2
    assert repo.find_slot_by_registration("UNKNOWN") is None

    # Occupied entries must be strictly ordered by (row, col): s2(1,2), s3(1,4), s1(2,3)
    assert repo.get_occupied_entries() == [(s2, v2), (s3, v3), (s1, v1)]

    # Case-insensitive colour query ordered by (row, col)
    assert repo.get_slots_by_colour("WHITE") == [s2, s1]
    assert repo.get_vehicles_by_colour("wHiTe") == [v2, v1]
    assert repo.get_slots_by_colour("black") == [s3]

    # Vacate s2 (one of the white cars)
    freed = repo.vacate_slot(s2.slot_id)
    assert freed == s2
    assert not repo.is_occupied(s2.slot_id)
    assert repo.find_slot_by_registration("REG-2") is None
    assert repo.get_occupied_entries() == [(s3, v3), (s1, v1)]
    assert repo.get_slots_by_colour("white") == [s1]

    # Vacating already-empty slot returns None
    assert repo.vacate_slot(s2.slot_id) is None

    # Last car of colour Black leaves -> bucket is cleaned up
    assert repo.vacate_slot(s3.slot_id) == s3
    assert repo.get_slots_by_colour("Black") == []
    assert repo.get_vehicles_by_colour("Black") == []


def test_nearest_slot_allocation_strategy_tie_breaking_and_idempotent_release() -> None:
    strategy = NearestSlotAllocationStrategy()
    # Tie on distance=2 between (2, 1), (1, 3), (1, 2); plus closer (3, 1) with distance=1
    s_close = _make_slot(3, 1, cols=3, distance=1)
    s_tie_2_1 = _make_slot(2, 1, cols=3, distance=2)
    s_tie_1_3 = _make_slot(1, 3, cols=3, distance=2)
    s_tie_1_2 = _make_slot(1, 2, cols=3, distance=2)

    strategy.initialize([s_tie_2_1, s_tie_1_3, s_close, s_tie_1_2])

    assert strategy.allocate_next() == s_close
    assert strategy.allocate_next() == s_tie_1_2
    assert strategy.allocate_next() == s_tie_1_3
    assert strategy.allocate_next() == s_tie_2_1
    assert strategy.allocate_next() is None

    # Idempotent double release must not duplicate slot in heap
    strategy.release(s_tie_1_3)
    strategy.release(s_tie_1_3)

    assert strategy.allocate_next() == s_tie_1_3
    assert strategy.allocate_next() is None
