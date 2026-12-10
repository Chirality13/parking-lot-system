from pathlib import Path
import sys

_SRC_DIR: str = str(Path(__file__).resolve().parent / "src")
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

from parking_lot.algorithm.distance_calculator import BfsSlotDistanceCalculator
from parking_lot.cli.executor import CommandExecutor
from parking_lot.cli.formatter import OutputFormatter
from parking_lot.repository.parking_repository import InMemoryParkingRepository
from parking_lot.service.parking_lot_service import ParkingLotService
from parking_lot.strategy.allocation_strategy import NearestSlotAllocationStrategy


def build_executor() -> CommandExecutor:
    """Compose and wire the parking lot application dependencies."""
    distance_calculator = BfsSlotDistanceCalculator()
    allocation_strategy = NearestSlotAllocationStrategy()
    repository = InMemoryParkingRepository()
    service = ParkingLotService(
        distance_calculator=distance_calculator,
        allocation_strategy=allocation_strategy,
        repository=repository,
    )
    formatter = OutputFormatter()
    return CommandExecutor(service=service, formatter=formatter)


def main(argv: list[str] | None = None) -> int:
    """CLI entry point reading commands from a file path argument."""
    args: list[str] = sys.argv[1:] if argv is None else argv
    if len(args) != 1:
        sys.stderr.write("Usage: python main.py <input_file>\n")
        return 1

    input_path: str = args[0]
    executor: CommandExecutor = build_executor()

    try:
        with open(input_path, "r", encoding="utf-8") as fh:
            outputs: list[str] = executor.execute_lines(fh)
    except OSError as exc:
        sys.stderr.write(f"Error reading input file '{input_path}': {exc}\n")
        return 1

    if outputs:
        sys.stdout.write("\n".join(outputs) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
