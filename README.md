# 2D Grid Parking Lot System

A high-performance, strictly typed 2D grid parking lot management system written in **Python 3.11+ standard library only** (zero third-party runtime dependencies; `pytest` is the only dev/test dependency).

---

## Prerequisites & Quick Start

- **Python:** 3.11 or newer
- **Runtime Dependencies:** None (standard library only)
- **Test Dependency:** `pytest`

### Commands

*(Use `python` instead of `python3` on Windows.)*

```bash
# Run the included sample input
python3 main.py sample_input.txt

# Run the CLI on a custom input file
python3 main.py <path/to/input.txt>

# Run unit and end-to-end tests (excluding the scale benchmark)
pytest -m "not perf" -v

# Run the 1000x1000 grid + 100,000-command performance benchmark
pytest -m perf -s
```

---

## Architecture & SOLID Design

```text
.
├── main.py                                      # Composition root & buffered CLI entry point
├── pyproject.toml                               # Pytest configuration & markers
├── sample_input.txt                             # Reference 5x7 sample input
├── src/
│   └── parking_lot/
│       ├── domain/
│       │   └── models.py                        # Frozen slotted value objects (Coordinate, Vehicle, ParkingSlot, GridMap)
│       ├── algorithm/
│       │   └── distance_calculator.py           # SlotDistanceCalculator ABC & BfsSlotDistanceCalculator
│       ├── datastructures/
│       │   └── sorted_int_set.py                # ChunkedSortedIntSet & ChunkedColourIndex (stdlib bisect/itertools)
│       ├── strategy/
│       │   └── allocation_strategy.py           # SlotAllocationStrategy ABC & NearestSlotAllocationStrategy
│       ├── repository/
│       │   └── parking_repository.py            # ParkingRepository ABC & InMemoryParkingRepository
│       ├── service/
│       │   ├── results.py                       # Immutable service result DTOs
│       │   └── parking_lot_service.py           # ParkingLotService (pure business orchestration)
│       └── cli/
│           ├── formatter.py                     # OutputFormatter (exact output formatting)
│           └── executor.py                      # CommandExecutor (streaming parser & dispatcher)
└── tests/
    ├── test_bfs_distance_calculator.py
    ├── test_sorted_int_set.py
    ├── test_repository.py
    ├── test_parking_lot_service.py
    ├── test_e2e_sample.py
    └── test_performance.py
```

### SOLID Principles Applied

- **Single Responsibility (SRP):** Routing (`BfsSlotDistanceCalculator`), slot selection (`NearestSlotAllocationStrategy`), indexed storage (`InMemoryParkingRepository`), business rules (`ParkingLotService`), formatting (`OutputFormatter`), and CLI parsing (`CommandExecutor`) are strictly isolated. Domain/service layers never parse CLI text or write to `stdout`.
- **Open/Closed (OCP):** New distance metrics (e.g., weighted terrain) or allocation policies (e.g., furthest-first, EV-priority) can be added by implementing `SlotDistanceCalculator` or `SlotAllocationStrategy` without modifying `ParkingLotService`.
- **Dependency Inversion (DIP):** `ParkingLotService` depends solely on abstract interfaces (`SlotDistanceCalculator`, `SlotAllocationStrategy`, `ParkingRepository`) wired at the single composition root in `main.py`.

---

## Algorithms, Data Structures & Complexity

1. **Single-Pass Byte-Indexed BFS (`BfsSlotDistanceCalculator`):**
   - Encodes the grid to flat ASCII `bytes` and tracks distances in a flat `list[int]` of size $R \times C$, packing coordinates into integer cell IDs (`r * cols + c`) in `collections.deque` to avoid tuple/object allocation inside the loop.
   - Traverses 4-directionally only onto `.` road cells (never through `P` or `#`), with explicit column-boundary guards to prevent row-wrap leakage.
   - Records each adjacent `P` slot's distance on first discovery directly during BFS—guaranteed to equal $\min(\text{adjacent reachable road/entrance distance}) + 1$ without a second grid pass—while discarding unreachable `P` pockets.

2. **Min-Heap + Availability Guard (`NearestSlotAllocationStrategy`):**
   - Uses `heapq` over 2-int `(distance, slot_id)` tuples for $O(K)$ `heapify` initialization and $O(\log K)$ allocation/release. Because `slot_id = (row - 1) * cols + (col - 1)` is strictly monotonic in `(row, col)`, tie-breaking is identical to `(distance, row, col)` with half the tuple overhead.
   - `_available_ids: set[int]` guarantees idempotent `release` calls so duplicate `leave` attempts can never corrupt the heap.

3. **Chunked Sorted Indexes (`ChunkedSortedIntSet` & `ChunkedColourIndex`):**
   - Built with Python's `bisect` and `itertools.chain.from_iterable` over bounded-size sorted chunks (`chunk_size = 512` for `status`, `256` for colour indexes) and a chunk-max array.
   - Maintains strict ascending `slot_id` order — equivalent to `(row ASC, col ASC)` — in $O(\log B + \text{chunk})$ insert/delete and $O(M)$ sorted iteration without sorting at query time.
   - `ChunkedColourIndex` stores parallel sorted chunks of slot IDs, registration strings, and pre-formatted `(row, col)` strings so colour queries assemble output via C-level `list.extend` with zero per-item dictionary lookups.

4. **O(1) Lookups & Per-Colour Caching (`InMemoryParkingRepository`):**
   - `_slot_grid: list[ParkingSlot | None]` provides $O(1)$ coordinate lookup.
   - `_reg_to_slot_id: dict[str, int]` provides $O(1)$ registration lookup.
   - `_colour_to_slot_ids: dict[str, ChunkedColourIndex]` indexes slots by lowercase colour (preserving original casing on `Vehicle.colour`), backed by per-colour invalidating caches (`_reg_colour_cache`, `_slot_colour_cache`) cleared only for the affected colour on `park`/`leave`.

### Complexity Table

Let $R, C$ be grid dimensions, $K$ be usable slots ($K \le R \cdot C$), $M$ be currently occupied slots, $M_c$ be occupied slots of colour $c$, and $B$ be the number of sorted chunks ($\lceil M / \text{chunk} \rceil$).

| Command | Time Complexity | Space Complexity |
|---|---|---|
| `create_parking_lot R C` | $O(R \cdot C)$ | $O(R \cdot C)$ |
| `park <reg> <colour>` | $O(\log K + \log B + \text{chunk})$ | $O(1)$ |
| `leave <row> <col>` | $O(\log K + \log B + \text{chunk})$ | $O(1)$ |
| `status` | $O(M)$ | $O(M)$ |
| `registration_numbers_for_cars_with_colour <c>` | $O(M_c)$ | $O(M_c)$ |
| `slot_numbers_for_cars_with_colour <c>` | $O(M_c)$ | $O(M_c)$ |
| `slot_number_for_registration_number <reg>` | $O(1)$ | $O(1)$ |

---

## Performance Benchmark

Measured via `pytest -m perf -s` on a deterministic `1000 x 1000` grid + `100,000` mixed commands (`tests/test_performance.py`, Python 3.14 on Windows):

| Metric | Measured Result |
|---|---|
| Usable slots discovered | `545,373` |
| Grid parse + BFS time | `2.0630s` |
| 100,000 commands execution + formatting | `1.8990s` |
| Total wall-clock time | `3.9621s` |

---

## Edge Cases & Design Assumptions

- **Command spelling:** `create_parking_lot <rows> <cols>` followed by `<rows>` grid lines; `GridMap.from_lines` strips `\r\n` and validates dimensions and single-entrance (`E`) invariants.
- **Unreachable `P` cells:** Cars cannot drive through `P` or `#` cells. Any `P` with no orthogonally adjacent reachable `.` or `E` cell is excluded from usable slots.
- **Duplicate registrations:** `park` rejects an already-parked registration number without consuming a slot from the allocation heap; the vehicle can re-park after `leave`.
- **Invalid or already-free `leave`:** `leave` on out-of-bounds coordinates, walls (`#`), roads (`.`), entrance (`E`), unreachable `P`, or an already-free `P` returns a descriptive error without mutating the repository or heap.
- **Colour casing:** Colour lookups (`registration_numbers_for_cars_with_colour`, `slot_numbers_for_cars_with_colour`) are case-insensitive, while `status` preserves the original colour casing supplied at `park` time. Empty colour buckets are cleaned up when the last car of that colour leaves.
- **Malformed inputs & CLI errors:** Missing/unreadable input files exit with status code `1` and a clean `stderr` message (no tracebacks). Unknown commands, wrong argument counts, non-integer coordinates, and truncated grids produce descriptive error lines and never crash.