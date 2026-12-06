import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import pytest


@pytest.fixture(autouse=True)
def _reset_shadowpack_registry():
    """每个用例前清空 ShadowPack 的跨实例共享状态。

    验收测试的元组写法会在同一个用例内多次构造 ``ShadowPack(16)`` 并要求
    状态共享（类内按 pages 维护进程内注册表），而参数化用例之间必须隔离，
    因此在用例开始前重置注册表。
    """
    from shadowpack.core import reset_registry

    reset_registry()
    yield
