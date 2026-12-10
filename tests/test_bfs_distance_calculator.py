import pytest

from parking_lot.algorithm.distance_calculator import BfsSlotDistanceCalculator
from parking_lot.domain.models import Coordinate, GridMap, ParkingSlot


def test_sample_5x7_grid_distances() -> None:
    lines: list[str] = [
        "E.....P",
        "P#P#P.P",
        "P.....#",
        "PP#P#.P",
        "P####.P",
    ]
    grid: GridMap = GridMap.from_lines(5, 7, lines)
    calculator = BfsSlotDistanceCalculator()

    slots: list[ParkingSlot] = calculator.compute_usable_slots(grid)
    assert len(slots) == 10

    actual_by_coord: dict[tuple[int, int], int] = {
        (slot.coordinate.row, slot.coordinate.col): slot.distance for slot in slots
    }
    assert (4, 1) not in actual_by_coord
    assert (5, 1) not in actual_by_coord

    expected: dict[tuple[int, int], int] = {
        (2, 1): 1,
        (2, 3): 3,
        (2, 5): 5,
        (1, 7): 6,
        (2, 7): 7,
        (4, 7): 9,
        (4, 4): 10,
        (5, 7): 10,
        (3, 1): 12,
        (4, 2): 12,
    }
    assert actual_by_coord == expected

    # Verify slot_id strictly matches (row, col) ordering
    assert [s.coordinate for s in slots] == sorted(s.coordinate for s in slots)


def test_slot_adjacent_to_two_roads_picks_minimum() -> None:
    lines: list[str] = [
        "E....",
        "#.#.#",
        "#P..#",
    ]
    grid: GridMap = GridMap.from_lines(3, 5, lines)
    slots: list[ParkingSlot] = BfsSlotDistanceCalculator().compute_usable_slots(grid)

    assert len(slots) == 1
    # Path via (2,2) -> (3,2) is length 3; path via (1,4)->(2,4)->(3,4)->(3,3)->(3,2) is longer
    assert slots[0].coordinate == Coordinate(3, 2)
    assert slots[0].distance == 3


def test_slot_adjacent_to_entrance_has_distance_one() -> None:
    lines: list[str] = [
        "EP",
        "P#",
    ]
    grid: GridMap = GridMap.from_lines(2, 2, lines)
    slots: list[ParkingSlot] = BfsSlotDistanceCalculator().compute_usable_slots(grid)

    assert [(s.coordinate.row, s.coordinate.col, s.distance) for s in slots] == [
        (1, 2, 1),
        (2, 1, 1),
    ]


def test_walled_off_entrance_produces_zero_usable_slots() -> None:
    lines: list[str] = [
        "E#P",
        "###",
        "P.P",
    ]
    grid: GridMap = GridMap.from_lines(3, 3, lines)
    slots: list[ParkingSlot] = BfsSlotDistanceCalculator().compute_usable_slots(grid)
    assert slots == []


def test_1x1_entrance_only_grid() -> None:
    grid: GridMap = GridMap.from_lines(1, 1, ["E"])
    slots: list[ParkingSlot] = BfsSlotDistanceCalculator().compute_usable_slots(grid)
    assert slots == []


def test_no_row_wrap_leakage_on_edges() -> None:
    # Row 1 ends with 'P' at (1, 4); Row 2 starts with '.' at (2, 1) next to 'E' at (2, 2).
    # Without column boundary guards, (2, 1) would wrap left to (1, 4) and mark (1, 4) reachable.
    # Similarly, Row 2 ends with 'P' at (2, 4) and Row 3 starts with '.' reachable via Row 2? No,
    # isolate Row 1 'P' and Row 3 'P' from roads while touching left/right edges.
    lines: list[str] = [
        "###P",
        ".E##",
        "#...",
        "P###",
    ]
    grid: GridMap = GridMap.from_lines(4, 4, lines)
    slots: list[ParkingSlot] = BfsSlotDistanceCalculator().compute_usable_slots(grid)
    assert slots == []


def test_entrance_validation_raises_value_error() -> None:
    calculator = BfsSlotDistanceCalculator()

    no_entrance = GridMap.from_lines(2, 2, ["..", "P."])
    with pytest.raises(ValueError):
        calculator.compute_usable_slots(no_entrance)

    two_entrances = GridMap.from_lines(2, 2, ["E.", ".E"])
    with pytest.raises(ValueError):
        calculator.compute_usable_slots(two_entrances)
