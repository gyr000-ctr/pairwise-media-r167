import math

import pytest

import texcap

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


def _t():
    return texcap.TexCap(8192, 0.25, 2)

CASES = [
    ('want_bool', lambda: isinstance(_t().want('a', 0), bool)),
    ('bytes_base', lambda: (_t().want('a', 0), _t().bytes_of('a', 0))[1] == 1024),
    ('level_count', lambda: (_t().want('a', 1), _t().level_count(1))[1] == 1),
    ('cap_enforced', lambda: ([_t().want('t%d' % i, 1) for i in range(5)], _t().evict(), _t().level_count(1) <= 2)[2]),
    ('watermark', lambda: ([_t().want('t%d' % i, 0) for i in range(12)], _t().evict(), _t().used() <= 6144)[2]),
    ('resident_sorted', lambda: (_t().want('b', 0), _t().want('a', 1), [x[0] for x in _t().resident()])[2] == ['a', 'b']),
    ('dup_want', lambda: (_t().want('a', 0), _t().want('a', 0), _t().used())[2] == 1024),
    ('empty_id', lambda: (_t().want('a', 0), _raises(lambda: _t().want('', 0)))[1]),
    ('lod_bool', lambda: (_t().want('a', 0), _raises(lambda: _t().want('a', True)))[1]),
    ('unknown_tex', lambda: (_t().want('a', 0), _raises(lambda: _t().bytes_of('zz', 0)))[1]),
    ('bad_budget', lambda: (_t().want('a', 0), _raises(lambda: texcap.TexCap(0, 0.25, 2)))[1]),
    ('bad_cap', lambda: (_t().want('a', 0), _raises(lambda: texcap.TexCap(8192, 0.25, 0)))[1]),
    ('bad_ratio', lambda: (_t().want('a', 0), _raises(lambda: texcap.TexCap(8192, 1.5, 2)))[1]),
    ('deterministic', lambda: (_t().want('a', 0) == _t().want('a', 0))),
    ('perf_50k', lambda: _under(lambda: [(_t().want('t%d' % (i % 64), i % 4), _t().evict()) for i in range(50000)], 0.25)),
]


@pytest.mark.parametrize("name,check", CASES, ids=[c[0] for c in CASES])
def test_spec(name, check):
    assert check() is True
