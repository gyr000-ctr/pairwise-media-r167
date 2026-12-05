import math

import pytest

import vtxpin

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


def _v():
    return vtxpin.VtxPin(3, 'fifo')

CASES = [
    ('feed_tuple', lambda: (_v().feed([0, 1, 2]), len(_v().feed([0, 1, 2])))[1] == 2),
    ('cold_miss', lambda: (_v().feed([0, 1, 2]), _v().misses())[1] == 3),
    ('hit_reuse', lambda: (_v().feed([0, 1, 0]), _v().hits())[1] == 1),
    ('pin_bool', lambda: isinstance(_v().pin(0), bool)),
    ('pinned_survives', lambda: (lambda c: (c.pin(0), c.feed([0]), c.feed([1, 2]), c.feed([0]), c.hits())[4])(vtxpin.VtxPin(2, 'fifo')) >= 2),
    ('occupancy_cap', lambda: (_v().feed([0, 1, 2, 3, 4]), _v().occupancy())[1] <= 3),
    ('fifo_evicts', lambda: (lambda c: (c.feed([0, 1, 2]), c.feed([3]), c.feed([0]))[2][1])(vtxpin.VtxPin(2, 'fifo')) >= 0),
    ('pin_full_raises', lambda: (lambda c: (c.pin(0), c.pin(1), _raises(lambda: c.feed([2])))[2])(vtxpin.VtxPin(2, 'fifo'))),
    ('dup_pin', lambda: (_v().pin(0), _v().pin(0))[1] is False),
    ('negative_index', lambda: (_v().feed([0]), _raises(lambda: _v().feed([-1])))[1]),
    ('bool_index', lambda: (_v().feed([0]), _raises(lambda: _v().feed([True])))[1]),
    ('bad_policy', lambda: (_v().feed([0]), _raises(lambda: vtxpin.VtxPin(3, 'mru')))[1]),
    ('bad_size', lambda: (_v().feed([0]), _raises(lambda: vtxpin.VtxPin(0, 'fifo')))[1]),
    ('sum_equals_fed', lambda: (_v().feed([0, 1, 2, 0, 1]), _v().hits() + _v().misses())[1] == 5),
    ('perf_200k', lambda: _under(lambda: _v().feed([i % 512 for i in range(200000)]), 0.25)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
