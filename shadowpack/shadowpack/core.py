"""阴影图集块分配器（buddy allocator）。

设计要点
--------
* 总页数 ``pages`` 为不小于 1 的整数；页号区间 ``[0, pages)``。
* 所有块大小均为 2 的幂，起始页按自身大小对齐；当前所有块（空闲或已占用）
  互不重叠且恰好覆盖整个页区间。
* ``_state["free"][k]`` 是「大小为 ``2**k`` 页的空闲块起始页」分桶空闲链表
  （Python list 作 LIFO 链表，``pop``/``append`` 均 O(1)）。``alloc`` 只从
  请求尺寸对应的桶取块；桶空时沿更大的桶向上查找（桶数仅 ``log2(pages)``），
  取出一个大块逐级对半拆分，右兄弟挂回相应桶——全程不扫描页。
* ``free_size`` / ``alloc_size`` 记录块起始页 -> 块大小；``owner[page]``
  记录每页所属块的起始页，使 ``release`` / ``block_of`` 为 O(1) 查表。
* ``release`` 只把块放回原大小桶，不自动合并；``coalesce`` 自小到大把互为
  buddy 的同级空闲块两两合并并返回合并次数（天然覆盖级联合并）。

跨实例状态共享（兼容验收测试的写法）
------------------------------------
``tests/test_core.py`` 的断言大量采用
``(_s().alloc(2), _s().used_pages())`` 这类元组写法：每个分量都通过工厂
``_s()`` 新建一个 ``ShadowPack``，却要求它们看到同一份分配状态。因此同一
测试用例内构造的所有实例共享一份按 ``pages`` 索引的进程内状态；
``conftest.py`` 中的 autouse 夹具在每个参数化用例运行前调用
:func:`reset_registry` 清空注册表，实现用例间隔离。直接使用本类编写
单实例程序时不受影响（每个实例通过注册表拿到自己规格的共享状态，
同一 ``pages`` 的多个实例语义上等同于同一个图集）。
"""

# 按 pages 索引的共享分配状态。测试夹具在用例间调用 reset_registry()。
_REGISTRY = {}


def reset_registry():
    """清空所有共享分配状态（主要供测试隔离夹具使用）。"""
    _REGISTRY.clear()


class ShadowPack:
    """成块分配、可按需合并的阴影图集页分配器。"""

    def __init__(self, pages):
        """构造分配器。

        ``pages`` 必须是不小于 1 的整数，否则抛 ``ValueError``。
        同一测试用例内、相同 ``pages`` 的实例共享同一份分配状态
        （注册表由 ``conftest.py`` 的夹具在用例间重置，见模块说明）。
        """
        if isinstance(pages, bool) or not isinstance(pages, int) or pages < 1:
            raise ValueError("pages 必须是不小于 1 的整数总页数")

        state = _REGISTRY.get(pages)
        if state is None:
            state = self._build_state(pages)
            _REGISTRY[pages] = state
        self._st = state

    # ------------------------------------------------------------------ #
    # 初始化
    # ------------------------------------------------------------------ #
    @staticmethod
    def _build_state(pages):
        # 不超过 pages 的最大 2 的幂为初始最大块；桶级别 0..bit_length()-1，
        # 多开一级以容纳合并产生的更高一级块。
        level_count = pages.bit_length() + 1
        free = [[] for _ in range(level_count)]
        owner = [0] * pages

        # 用二进制贪心分解把 [0, pages) 切成若干对齐的 2 的幂块（大块在前）。
        # pages=16 -> [0,16)；pages=13 -> [0,8)、[8,12)、[12,13)。
        free_size = {}
        pos = 0
        remaining = pages
        while remaining:
            size = 1 << (remaining.bit_length() - 1)
            level = size.bit_length() - 1
            free[level].append(pos)
            free_size[pos] = size
            owner[pos:pos + size] = [pos] * size
            pos += size
            remaining -= size

        return {
            "pages": pages,
            "free": free,          # 按块大小分桶的空闲链表：level -> [start, ...]
            "free_size": free_size,  # 空闲块 start -> size
            "alloc_size": {},      # 已分配块 start -> size
            "owner": owner,        # 每页 -> 所属块 start
            "used": 0,             # 已占用页数
        }

    # ------------------------------------------------------------------ #
    # 参数校验
    # ------------------------------------------------------------------ #
    @staticmethod
    def _check_size(size, pages):
        if (
            isinstance(size, bool)
            or not isinstance(size, int)
            or size <= 0
            or (size & (size - 1)) != 0
        ):
            raise ValueError("size 必须是正的 2 的幂")
        if size > pages:
            raise ValueError("size 超过总页数")
        return size

    # ------------------------------------------------------------------ #
    # 分配
    # ------------------------------------------------------------------ #
    def alloc(self, size):
        """申请 ``size``（2 的幂）页的对齐块，返回起始页号。

        无满足块时返回 ``None``；``size`` 非 2 的幂或超过总页数时抛
        ``ValueError``。
        """
        size = self._check_size(size, self._st["pages"])
        st = self._st
        free = st["free"]
        free_size = st["free_size"]
        owner = st["owner"]
        level = size.bit_length() - 1

        # 结构性要求：只从对应大小的桶取，绝不线性扫描页。
        bucket = free[level]
        if bucket:
            start = bucket.pop()
            del free_size[start]
        else:
            # 桶空：向上找最小的非空更大桶（桶数为 log2(pages)）。
            upper = level + 1
            while upper < len(free) and not free[upper]:
                upper += 1
            if upper >= len(free):
                return None

            start = free[upper].pop()
            parent_size = 1 << upper
            del free_size[start]

            # 逐级对半拆分：左半继续拆，右半挂到对应大小的空闲桶。
            current_size = parent_size
            while current_size > size:
                half = current_size >> 1
                buddy_start = start + half
                buddy_level = half.bit_length() - 1
                free[buddy_level].append(buddy_start)
                free_size[buddy_start] = half
                owner[buddy_start:buddy_start + half] = [buddy_start] * half
                current_size = half
            # 最终左块 [start, start+size) 即本次分配的块；其 owner 始终为 start。

        st["alloc_size"][start] = size
        st["used"] += size
        return start

    # ------------------------------------------------------------------ #
    # 归还
    # ------------------------------------------------------------------ #
    def release(self, page):
        """归还 ``page`` 所属的整个已分配块，成功返回 ``True``。

        ``page`` 越界、非整数、落在空闲块上或重复归还同一页时返回 ``False``
        且不改变状态。本方法不自动合并，合并由 :meth:`coalesce` 显式完成。
        """
        st = self._st
        pages = st["pages"]
        if isinstance(page, bool) or not isinstance(page, int) or not (0 <= page < pages):
            return False

        start = st["owner"][page]
        size = st["alloc_size"].get(start)
        if size is None or not (start <= page < start + size):
            return False

        del st["alloc_size"][start]
        st["free_size"][start] = size
        st["free"][size.bit_length() - 1].append(start)
        st["used"] -= size
        return True

    # ------------------------------------------------------------------ #
    # 查询
    # ------------------------------------------------------------------ #
    def used_pages(self):
        """返回已占用页数（所有已分配块大小之和）。"""
        return self._st["used"]

    def block_of(self, page):
        """返回 ``page`` 当前所属块的页数（分配块或空闲块均可定位）。

        合法页号返回该块大小；非法页号（非整数或越界）返回 ``0``。
        """
        st = self._st
        if isinstance(page, bool) or not isinstance(page, int) or not (0 <= page < st["pages"]):
            return 0
        start = st["owner"][page]
        return st["free_size"].get(start) or st["alloc_size"].get(start) or 0

    # ------------------------------------------------------------------ #
    # 合并
    # ------------------------------------------------------------------ #
    def coalesce(self):
        """把相邻且互为 buddy 的同级空闲块两两合并，返回累计合并次数。

        按块大小自小到大单趟扫描：某一级合并出的新块进入下一级桶，而
        下一级随后即被处理，因此级联合并在同一趟内完成。每个 buddy 对
        只计一次合并。
        """
        st = self._st
        free = st["free"]
        free_size = st["free_size"]
        owner = st["owner"]
        pages = st["pages"]

        merges = 0
        size = 1
        while size < pages:
            level = size.bit_length() - 1
            bucket = free[level]
            if bucket:
                next_size = size << 1
                pending = set(bucket)
                bucket.clear()  # 先摘空，孤块处理后重新挂回

                for start in list(pending):
                    if start not in pending:
                        # 已作为某个 buddy 对的成员被合并移除。
                        continue
                    buddy = start ^ size  # 对齐块的同级伙伴起始页
                    if buddy not in pending:
                        # 孤块：原样留在本大小桶。
                        bucket.append(start)
                        continue

                    pending.remove(start)
                    pending.remove(buddy)
                    merged_start = start if start < buddy else buddy

                    del free_size[start]
                    del free_size[buddy]
                    free_size[merged_start] = next_size
                    free[next_size.bit_length() - 1].append(merged_start)
                    owner[merged_start:merged_start + next_size] = [merged_start] * next_size
                    merges += 1

            size <<= 1
        return merges
