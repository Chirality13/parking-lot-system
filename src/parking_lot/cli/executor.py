from collections.abc import Iterable, Iterator

from parking_lot.cli.formatter import OutputFormatter
from parking_lot.service.parking_lot_service import ParkingLotService


class CommandExecutor:
    """Parses CLI command streams and dispatches them to ParkingLotService."""

    _service: ParkingLotService
    _formatter: OutputFormatter

    def __init__(
        self, service: ParkingLotService, formatter: OutputFormatter
    ) -> None:
        self._service = service
        self._formatter = formatter

    def execute_lines(self, lines: Iterable[str]) -> list[str]:
        """Execute all commands from lines and return formatted output lines."""
        it: Iterator[str] = iter(lines)
        outputs: list[str] = []

        for raw_line in it:
            stripped: str = raw_line.strip()
            if not stripped:
                continue

            tokens: list[str] = stripped.split()
            cmd: str = tokens[0]

            if cmd == "create_parking_lot":
                if len(tokens) != 3:
                    outputs.append(f"Invalid command: {stripped}")
                    continue
                try:
                    rows: int = int(tokens[1])
                    cols: int = int(tokens[2])
                except ValueError:
                    outputs.append(f"Invalid command: {stripped}")
                    continue

                grid_lines: list[str] = []
                eof_hit: bool = False
                if rows > 0:
                    for _ in range(rows):
                        next_line: str | None = next(it, None)
                        if next_line is None:
                            eof_hit = True
                            break
                        grid_lines.append(next_line)

                if eof_hit:
                    outputs.append(
                        f"Invalid command: expected {rows} grid lines for create_parking_lot"
                    )
                    break

                outputs.append(
                    self._formatter.format_create_lot(
                        self._service.create_parking_lot(rows, cols, grid_lines)
                    )
                )

            elif cmd == "park":
                if len(tokens) != 3:
                    outputs.append(f"Invalid command: {stripped}")
                    continue
                outputs.append(
                    self._formatter.format_park(
                        self._service.park(tokens[1], tokens[2])
                    )
                )

            elif cmd == "leave":
                if len(tokens) != 3:
                    outputs.append(f"Invalid command: {stripped}")
                    continue
                try:
                    row: int = int(tokens[1])
                    col: int = int(tokens[2])
                except ValueError:
                    outputs.append(f"Invalid command: {stripped}")
                    continue
                outputs.append(
                    self._formatter.format_leave(self._service.leave(row, col))
                )

            elif cmd == "status":
                if len(tokens) != 1:
                    outputs.append(f"Invalid command: {stripped}")
                    continue
                outputs.extend(
                    self._formatter.format_status(self._service.status())
                )

            elif cmd == "registration_numbers_for_cars_with_colour":
                if len(tokens) != 2:
                    outputs.append(f"Invalid command: {stripped}")
                    continue
                outputs.append(
                    self._formatter.format_lookup(
                        self._service.registration_numbers_for_colour(tokens[1])
                    )
                )

            elif cmd == "slot_numbers_for_cars_with_colour":
                if len(tokens) != 2:
                    outputs.append(f"Invalid command: {stripped}")
                    continue
                outputs.append(
                    self._formatter.format_lookup(
                        self._service.slot_numbers_for_colour(tokens[1])
                    )
                )

            elif cmd == "slot_number_for_registration_number":
                if len(tokens) != 2:
                    outputs.append(f"Invalid command: {stripped}")
                    continue
                outputs.append(
                    self._formatter.format_slot_lookup(
                        self._service.slot_number_for_registration(tokens[1])
                    )
                )

            else:
                outputs.append(f"Invalid command: {stripped}")

        return outputs
