from bisect import bisect_left
from collections.abc import Iterator
from itertools import chain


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
        return chain.from_iterable(self._chunks)

    def clear(self) -> None:
        """Remove all elements from the set."""
        self._chunks.clear()
        self._maxes.clear()
        self._len = 0


class ChunkedColourIndex:
    """Parallel chunked sorted index storing slot IDs, registrations, and formatted slots."""

    __slots__ = (
        "_id_chunks",
        "_reg_chunks",
        "_slot_chunks",
        "_maxes",
        "_len",
        "_chunk_size",
    )

    _id_chunks: list[list[int]]
    _reg_chunks: list[list[str]]
    _slot_chunks: list[list[str]]
    _maxes: list[int]
    _len: int
    _chunk_size: int

    def __init__(self, chunk_size: int = 256) -> None:
        if chunk_size <= 0:
            raise ValueError("chunk_size must be positive.")
        self._id_chunks = []
        self._reg_chunks = []
        self._slot_chunks = []
        self._maxes = []
        self._len = 0
        self._chunk_size = chunk_size

    def add(self, slot_id: int, reg: str, slot_str: str) -> None:
        """Insert (slot_id, reg, slot_str) maintaining ascending slot_id order."""
        if not self._id_chunks:
            self._id_chunks.append([slot_id])
            self._reg_chunks.append([reg])
            self._slot_chunks.append([slot_str])
            self._maxes.append(slot_id)
            self._len = 1
            return

        chunk_idx: int = bisect_left(self._maxes, slot_id)
        if chunk_idx == len(self._id_chunks):
            chunk_idx -= 1
            id_chunk: list[int] = self._id_chunks[chunk_idx]
            id_chunk.append(slot_id)
            self._reg_chunks[chunk_idx].append(reg)
            self._slot_chunks[chunk_idx].append(slot_str)
            self._maxes[chunk_idx] = slot_id
        else:
            id_chunk = self._id_chunks[chunk_idx]
            pos: int = bisect_left(id_chunk, slot_id)
            if pos < len(id_chunk) and id_chunk[pos] == slot_id:
                self._reg_chunks[chunk_idx][pos] = reg
                self._slot_chunks[chunk_idx][pos] = slot_str
                return
            id_chunk.insert(pos, slot_id)
            self._reg_chunks[chunk_idx].insert(pos, reg)
            self._slot_chunks[chunk_idx].insert(pos, slot_str)

        self._len += 1
        if len(id_chunk) > 2 * self._chunk_size:
            mid: int = len(id_chunk) // 2

            right_ids: list[int] = id_chunk[mid:]
            del id_chunk[mid:]
            self._maxes[chunk_idx] = id_chunk[-1]
            self._id_chunks.insert(chunk_idx + 1, right_ids)
            self._maxes.insert(chunk_idx + 1, right_ids[-1])

            reg_chunk: list[str] = self._reg_chunks[chunk_idx]
            right_regs: list[str] = reg_chunk[mid:]
            del reg_chunk[mid:]
            self._reg_chunks.insert(chunk_idx + 1, right_regs)

            slot_chunk: list[str] = self._slot_chunks[chunk_idx]
            right_slots: list[str] = slot_chunk[mid:]
            del slot_chunk[mid:]
            self._slot_chunks.insert(chunk_idx + 1, right_slots)

    def discard(self, slot_id: int) -> None:
        """Remove slot_id and its parallel metadata if present."""
        if not self._id_chunks:
            return

        chunk_idx: int = bisect_left(self._maxes, slot_id)
        if chunk_idx == len(self._id_chunks):
            return

        id_chunk: list[int] = self._id_chunks[chunk_idx]
        pos: int = bisect_left(id_chunk, slot_id)
        if pos == len(id_chunk) or id_chunk[pos] != slot_id:
            return

        was_last: bool = pos == len(id_chunk) - 1
        del id_chunk[pos]
        del self._reg_chunks[chunk_idx][pos]
        del self._slot_chunks[chunk_idx][pos]
        self._len -= 1

        if not id_chunk:
            del self._id_chunks[chunk_idx]
            del self._reg_chunks[chunk_idx]
            del self._slot_chunks[chunk_idx]
            del self._maxes[chunk_idx]
        elif was_last:
            self._maxes[chunk_idx] = id_chunk[-1]

    def __len__(self) -> int:
        return self._len

    def __bool__(self) -> bool:
        return self._len > 0

    def __iter__(self) -> Iterator[int]:
        return chain.from_iterable(self._id_chunks)

    def get_registrations(self) -> list[str]:
        """Return all registration numbers in ascending slot_id order."""
        out: list[str] = []
        for chunk in self._reg_chunks:
            out.extend(chunk)
        return out

    def get_slot_strings(self) -> list[str]:
        """Return all formatted slot strings in ascending slot_id order."""
        out: list[str] = []
        for chunk in self._slot_chunks:
            out.extend(chunk)
        return out
