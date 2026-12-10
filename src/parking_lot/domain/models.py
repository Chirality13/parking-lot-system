from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True, slots=True, order=True)
class Coordinate:
    """1-indexed 2D grid coordinate ordered by (row, col)."""

    row: int
    col: int

    def format(self) -> str:
        """Return coordinate formatted as '(row, col)'."""
        return f"({self.row}, {self.col})"


@dataclass(frozen=True, slots=True)
class Vehicle:
    """Parked vehicle value object."""

    registration_number: str
    colour: str


@dataclass(frozen=True, slots=True)
class ParkingSlot:
    """Usable parking slot with precomputed flat ID and entrance distance."""

    slot_id: int
    coordinate: Coordinate
    distance: int


@dataclass(frozen=True, slots=True)
class GridMap:
    """Flat 1D representation of a 2D parking lot grid."""

    rows: int
    cols: int
    cells: str

    def __post_init__(self) -> None:
        if self.rows <= 0 or self.cols <= 0:
            raise ValueError("Grid dimensions must be positive integers.")
        if len(self.cells) != self.rows * self.cols:
            raise ValueError(
                f"Expected {self.rows * self.cols} cells, got {len(self.cells)}."
            )

    @classmethod
    def from_lines(cls, rows: int, cols: int, lines: Sequence[str]) -> "GridMap":
        """Build a GridMap from raw grid lines after stripping trailing CR/LF."""
        if rows <= 0 or cols <= 0:
            raise ValueError("Grid dimensions must be positive integers.")
        if len(lines) != rows:
            raise ValueError(f"Expected {rows} grid lines, got {len(lines)}.")

        stripped_lines: list[str] = []
        for idx, line in enumerate(lines, start=1):
            stripped = line.rstrip("\r\n")
            if len(stripped) != cols:
                raise ValueError(
                    f"Grid line {idx} has length {len(stripped)}, expected {cols}."
                )
            stripped_lines.append(stripped)

        return cls(rows=rows, cols=cols, cells="".join(stripped_lines))
