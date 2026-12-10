import random
import time

import pytest

from main import build_executor


def _generate_grid_lines(rows: int, cols: int, seed: int) -> list[str]:
    """Deterministically build a 1000x1000 grid with roads, P slots, walls, and pockets."""
    rng = random.Random(seed)
    lines: list[str] = []

    for r in range(rows):
        row_chars: list[str] = []
        is_horiz_road: bool = r % 3 == 0 and r < rows - 25
        for c in range(cols):
            if r == 0 and c == 0:
                row_chars.append("E")
            elif r >= rows - 20 and c >= cols - 20:
                # Isolated pocket walled off from the rest of the grid
                if r == rows - 20 or c == cols - 20:
                    row_chars.append("#")
                else:
                    row_chars.append("P")
            elif is_horiz_road or (c % 20 == 0 and c < cols - 25):
                row_chars.append(".")
            elif rng.random() < 0.12:
                row_chars.append("#")
            else:
                row_chars.append("P")
        lines.append("".join(row_chars))

    return lines


def _generate_commands(count: int, seed: int) -> list[str]:
    """Deterministically generate 100,000 mixed parking lot commands."""
    rng = random.Random(seed + 1)
    colours: list[str] = [
        "White",
        "white",
        "Black",
        "BLACK",
        "Red",
        "red",
        "Blue",
        "Silver",
        "Grey",
        "Green",
        "Yellow",
        "Orange",
        "Brown",
        "Maroon",
        "Gold",
    ]

    commands: list[str] = []
    parked_regs: list[str] = []
    reg_counter: int = 0

    for i in range(count):
        if i in (24_999, 49_999, 74_999, 99_999):
            commands.append("status")
            continue

        roll: float = rng.random()
        if roll < 0.55:
            reg_counter += 1
            reg: str = f"KA-01-XX-{reg_counter:06d}"
            colour: str = colours[rng.randrange(len(colours))]
            parked_regs.append(reg)
            commands.append(f"park {reg} {colour}")
        elif roll < 0.75:
            # Target near-entrance region where slots are actively occupied
            row: int = rng.randint(1, 250)
            col: int = rng.randint(1, 250)
            commands.append(f"leave {row} {col}")
        elif roll < 0.86:
            if parked_regs:
                reg = parked_regs[rng.randrange(len(parked_regs))]
            else:
                reg = "KA-01-XX-000000"
            commands.append(f"slot_number_for_registration_number {reg}")
        elif roll < 0.93:
            colour = colours[rng.randrange(len(colours))]
            commands.append(f"registration_numbers_for_cars_with_colour {colour}")
        else:
            colour = colours[rng.randrange(len(colours))]
            commands.append(f"slot_numbers_for_cars_with_colour {colour}")

    return commands


@pytest.mark.perf
def test_1000x1000_grid_and_100k_commands_performance() -> None:
    rows: int = 1000
    cols: int = 1000
    grid_lines: list[str] = _generate_grid_lines(rows, cols, seed=42)
    commands: list[str] = _generate_commands(100_000, seed=42)

    executor = build_executor()

    t_grid_start: float = time.perf_counter()
    create_outputs: list[str] = executor.execute_lines(
        [f"create_parking_lot {rows} {cols}", *grid_lines]
    )
    t_grid_end: float = time.perf_counter()

    t_cmd_start: float = time.perf_counter()
    cmd_outputs: list[str] = executor.execute_lines(commands)
    t_cmd_end: float = time.perf_counter()

    grid_time: float = t_grid_end - t_grid_start
    cmd_time: float = t_cmd_end - t_cmd_start
    total_time: float = grid_time + cmd_time

    assert len(create_outputs) == 1
    assert create_outputs[0].startswith("Created a parking lot with ")
    usable_slots: int = int(create_outputs[0].split()[5])
    assert usable_slots > 300_000
    assert len(cmd_outputs) >= 100_000

    print()
    print(f"Usable slots discovered: {usable_slots:,}")
    print(f"Grid parse + BFS time:   {grid_time:.4f}s")
    print(f"100,000 commands time:   {cmd_time:.4f}s")
    print(f"Total wall-clock time:   {total_time:.4f}s")

    assert total_time < 5.0
