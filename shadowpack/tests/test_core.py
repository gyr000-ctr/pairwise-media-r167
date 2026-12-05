import math

import pytest

import shadowpack


def _raises(fn):
    try:
        fn()
    except Exception:
        return True
    return False


def _under(fn, limit):
    import time
    t0 = time.perf_counter()
    fn()
    return (time.perf_counter() - t0) <= limit


def _s():
    return shadowpack.ShadowPack(16)

CASES = [
    ("alloc_ok", lambda: isinstance(_s().alloc(1), int)),
    ("alloc_first", lambda: _s().alloc(1) == 0),
    ("alloc_size4", lambda: (_s().alloc(4), _s().block_of(0))[1] == 4),
    ("used_after_alloc", lambda: (_s().alloc(2), _s().used_pages())[1] == 2),
    ("release_true", lambda: (_s().alloc(2), _s().release(0))[1] is True),
    ("release_frees", lambda: (_s().alloc(2), _s().release(0), _s().used_pages())[2] == 0),
    ("release_twice", lambda: (_s().alloc(2), _s().release(0), _s().release(0))[2] is False),
    ("coalesce_counts", lambda: ([_s().alloc(2) for _ in range(8)], [_s().release(i * 2) for i in range(8)], _s().coalesce())[2] >= 1),
    ("block_grows", lambda: ([_s().alloc(2) for _ in range(8)], [_s().release(i * 2) for i in range(8)], _s().coalesce(), _s().block_of(0))[3] > 2),
    ("exhaust", lambda: ([_s().alloc(8) for _ in range(2)], _s().alloc(8))[1] is None),
    ("bad_power", lambda: (_s().alloc(1), _raises(lambda: _s().alloc(3)))[1]),
    ("too_large", lambda: (_s().alloc(1), _raises(lambda: _s().alloc(64)))[1]),
    ("bad_pages", lambda: (_s().alloc(1), _raises(lambda: shadowpack.ShadowPack(0)))[1]),
    ("release_unknown", lambda: (_s().alloc(1), _s().release(0), _s().release(0))[2] is False),
    ("perf_100k", lambda: _under(lambda: [(_s().alloc(1), _s().release(i % 16)) for i in range(100000)], 0.25)),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
