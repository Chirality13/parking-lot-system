import random

from parking_lot.datastructures.sorted_int_set import ChunkedSortedIntSet


def test_basic_operations_and_chunk_maintenance() -> None:
    s = ChunkedSortedIntSet(chunk_size=2)
    assert len(s) == 0
    assert not s
    assert list(s) == []

    # Add elements and duplicates
    for val in [10, 5, 20, 15, 10, 5, 1, 25, 30, 12]:
        s.add(val)

    assert len(s) == 8
    assert bool(s) is True
    assert list(s) == [1, 5, 10, 12, 15, 20, 25, 30]
    assert 12 in s
    assert 99 not in s

    # Discard missing element is a no-op
    s.discard(999)
    assert len(s) == 8

    # Discard chunk max elements and force empty chunk deletion
    s.discard(30)
    assert 30 not in s
    assert list(s) == [1, 5, 10, 12, 15, 20, 25]

    for val in [25, 20, 15, 12, 10, 5, 1]:
        s.discard(val)

    assert len(s) == 0
    assert not s
    assert list(s) == []

    # Clear works cleanly
    s.add(42)
    s.clear()
    assert len(s) == 0
    assert list(s) == []


def test_randomized_fuzz_matches_python_set() -> None:
    rng = random.Random(20261210)
    chunked = ChunkedSortedIntSet(chunk_size=16)
    reference: set[int] = set()

    for step in range(5000):
        value: int = rng.randint(0, 3000)
        if rng.random() < 0.6:
            chunked.add(value)
            reference.add(value)
        else:
            chunked.discard(value)
            reference.discard(value)

        if step % 250 == 0:
            assert len(chunked) == len(reference)
            assert list(chunked) == sorted(reference)
            probe: int = rng.randint(0, 3000)
            assert (probe in chunked) == (probe in reference)

    assert len(chunked) == len(reference)
    assert list(chunked) == sorted(reference)
