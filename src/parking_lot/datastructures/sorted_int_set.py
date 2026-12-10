from bisect import bisect_left
from collections.abc import Iterator


class ChunkedSortedIntSet:
    """Sorted integer set backed by bounded-size chunks and max-element index."""

    __slots__ = ("_chunks", "_maxes", "_len", "_chunk_size")

    _chunks: list[list[int]]
    _maxes: list[int]
    _len: int
    _chunk_size: int

    def __init__(self, chunk_size: int = 512) -> None:
        if chunk_size <= 0:
            raise ValueError("chunk_size must be positive.")
        self._chunks = []
        self._maxes = []
        self._len = 0
        self._chunk_size = chunk_size

    def add(self, value: int) -> None:
        """Insert value if not already present, preserving sorted order."""
        if not self._chunks:
            self._chunks.append([value])
            self._maxes.append(value)
            self._len = 1
            return

        chunk_idx: int = bisect_left(self._maxes, value)
        if chunk_idx == len(self._chunks):
            chunk_idx -= 1
            chunk: list[int] = self._chunks[chunk_idx]
            chunk.append(value)
            self._maxes[chunk_idx] = value
        else:
            chunk = self._chunks[chunk_idx]
            pos: int = bisect_left(chunk, value)
            if pos < len(chunk) and chunk[pos] == value:
                return
            chunk.insert(pos, value)

        self._len += 1
        if len(chunk) > 2 * self._chunk_size:
            mid: int = len(chunk) // 2
            right: list[int] = chunk[mid:]
            del chunk[mid:]
            self._maxes[chunk_idx] = chunk[-1]
            self._chunks.insert(chunk_idx + 1, right)
            self._maxes.insert(chunk_idx + 1, right[-1])

    def discard(self, value: int) -> None:
        """Remove value if present; no-op otherwise."""
        if not self._chunks:
            return

        chunk_idx: int = bisect_left(self._maxes, value)
        if chunk_idx == len(self._chunks):
            return

        chunk: list[int] = self._chunks[chunk_idx]
        pos: int = bisect_left(chunk, value)
        if pos == len(chunk) or chunk[pos] != value:
            return

        was_last: bool = pos == len(chunk) - 1
        del chunk[pos]
        self._len -= 1

        if not chunk:
            del self._chunks[chunk_idx]
            del self._maxes[chunk_idx]
        elif was_last:
            self._maxes[chunk_idx] = chunk[-1]

    def __contains__(self, value: int) -> bool:
        if not self._chunks:
            return False
        chunk_idx: int = bisect_left(self._maxes, value)
        if chunk_idx == len(self._chunks):
            return False
        chunk: list[int] = self._chunks[chunk_idx]
        pos: int = bisect_left(chunk, value)
        return pos < len(chunk) and chunk[pos] == value

    def __len__(self) -> int:
        return self._len

    def __bool__(self) -> bool:
        return self._len > 0

    def __iter__(self) -> Iterator[int]:
        for chunk in self._chunks:
            yield from chunk

    def clear(self) -> None:
        """Remove all elements from the set."""
        self._chunks.clear()
        self._maxes.clear()
        self._len = 0
