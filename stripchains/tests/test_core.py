import math

import pytest

import stripchains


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


T = [(0, 1, 2), (0, 2, 3), (0, 3, 4), (0, 4, 5)]


def _s():
    return stripchains.StripChains(T, 4)

CASES = [
    ("strips_type", lambda: isinstance(_s().strips(), list)),
    ("coverage_all", lambda: (_s().coverage() == 4)),
    ("count_positive", lambda: _s().count() >= 1),
    ("splits_nonneg", lambda: (_s().strips(), _s().splits())[1] >= 0),
    ("max_len_respected", lambda: (_s().strips(), all(len(x) <= 4 for x in _s().strips()))[1]),
    ("long_chain_splits", lambda: stripchains.StripChains([(0, 1, 2), (2, 3, 4), (4, 5, 6)], 4).splits() >= 1),
    ("single_tri", lambda: stripchains.StripChains([(0, 1, 2)], 4).coverage() == 1),
    ("degenerate", lambda: (_s().coverage(), _raises(lambda: stripchains.StripChains([(0, 0, 1)], 4)))[1]),
    ("negative", lambda: (_s().coverage(), _raises(lambda: stripchains.StripChains([(-1, 0, 1)], 4)))[1]),
    ("bool_vertex", lambda: (_s().coverage(), _raises(lambda: stripchains.StripChains([(True, 1, 2)], 4)))[1]),
    ("duplicate_tri", lambda: (_s().coverage(), _raises(lambda: stripchains.StripChains([(0, 1, 2), (0, 1, 2)], 4)))[1]),
    ("bad_max_len", lambda: (_s().coverage(), _raises(lambda: stripchains.StripChains(T, 2)))[1]),
    ("empty", lambda: stripchains.StripChains([], 4).coverage() == 0),
    ("count_match", lambda: (_s().strips(), _s().count() == len(_s().strips()))[1]),
    ("perf_20k", lambda: _under(lambda: stripchains.StripChains([(i, i + 1, i + 2) for i in range(0, 40000, 2)], 16), 0.3)),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
