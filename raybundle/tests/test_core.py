import math

import pytest

import raybundle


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


BOXES = [(0.0, 0.0, 10.0, 10.0), (20.0, 0.0, 30.0, 10.0)]
PKT = [(5.0, 5.0, 0.0, 1.0), (5.0, 6.0, 0.0, 1.0), (25.0, 5.0, 0.0, 1.0), (25.0, 6.0, 0.0, 1.0)]


def _r():
    return raybundle.RayBundle(BOXES)

CASES = [
    ("trace_list", lambda: isinstance(_r().trace(PKT), list)),
    ("trace_len", lambda: (_r().trace(PKT), len(_r().trace(PKT)))[1] == 4),
    ("hit_first", lambda: (_r().trace(PKT), _r().trace(PKT)[0])[1] == 0),
    ("miss_marker", lambda: (_r().trace([(50.0, 50.0, 1.0, 0.0)] * 4), -1 in _r().trace([(50.0, 50.0, 1.0, 0.0)] * 4))[1]),
    ("visited_int", lambda: (_r().trace(PKT), isinstance(_r().visited(), int))[1]),
    ("packets_count", lambda: (_r().trace(PKT), _r().packets())[1] == 1),
    ("bundle_hit_true", lambda: (_r().trace([(5.0, 5.0, 0.0, 1.0)] * 4), _r().bundle_hit([(5.0, 5.0, 0.0, 1.0)] * 4))[1] is True),
    ("bundle_hit_false", lambda: (_r().trace(PKT), _r().bundle_hit(PKT))[1] is False),
    ("zero_dir", lambda: (_r().trace(PKT), _raises(lambda: _r().trace([(0.0, 0.0, 0.0, 0.0)] * 4)))[1]),
    ("bad_len", lambda: (_r().trace(PKT), _raises(lambda: _r().trace(PKT[:3])))[1]),
    ("bad_box", lambda: (_r().trace(PKT), _raises(lambda: raybundle.RayBundle([(1.0, 0.0, 0.0, 1.0)])))[1]),
    ("empty_boxes", lambda: raybundle.RayBundle([]).trace(PKT) == [-1, -1, -1, -1]),
    ("visited_bounded", lambda: (_r().trace(PKT), _r().visited() <= 4 * len(BOXES))[1]),
    ("visited_positive", lambda: (_r().trace(PKT), _r().visited() >= 1)[1]),
    ("perf_10k", lambda: _under(lambda: [_r().trace(PKT) for _ in range(10000)], 0.3)),]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
