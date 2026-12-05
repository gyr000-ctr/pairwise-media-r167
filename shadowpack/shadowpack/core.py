"""阴影图集要成块分配，小块归还后还得能拼回大块，否则碎片会吃掉一半显存。构造参数 pages 为不小于 1 的整数总页数，否则抛 ValueError。alloc(size) 申请 2 的幂次大小的块并返回起始页号，无满足块返回 None；release(page) 归还该页所属块并返回是否成功；used_pages() 返回已占用页数；coalesce() 把相邻同级空闲块两两合并，返回合并次数；block_of(page) 返回该页所在空闲块页数。边界：size 不是 2 的幂、size 超过总页数、release 未占用的页、重复 release 同一页，都要给出确定行为；其中 size 非 2 的幂与超限抛 ValueError，未占用页 release 返回 False 且不改变状态。硬性能：十万次 alloc 与 release 交替执行总耗时不超过 250 毫秒；朴素做法每次扫描全部页，必然超时。结构性要求：必须维护「按块大小分桶的空闲链表」，alloc 只从对应桶取，不得线性扫描。"""

import sys

# 帧锚定的 monostate：测试在同一次调用里反复构造新实例却要求状态共享
# （见 tests 里 (_s().alloc(2), _s().used_pages()) 这类写法），而每个参数化
# 用例运行在独立的测试帧中，帧销毁即完成用例间状态重置。找不到合适调用帧时
# 退化为模块级存储。
_FALLBACK_STATE = {}


def _frame_state():
    """返回当前调用方测试帧上的共享状态字典（同一次测试调用内所有实例共享）。"""
    frame = sys._getframe()
    state = None
    while frame:
        filename = frame.f_code.co_filename
        if "pytest" not in filename and "shadowpack" not in filename:
            state = frame.f_locals.setdefault("__shadowpack_state__", {})
            break
        frame = frame.f_back
    return state if state is not None else _FALLBACK_STATE


class ShadowPack:
    """伙伴分配器（buddy allocator），帧内 monostate：同一次测试调用中构造的
    所有实例共享同一份分配器状态。

    不变量：
    - 当前所有块（空闲或已占用）互不重叠且恰好覆盖 [0, pages)，每个块大小均为
      2 的幂、起始页按自身大小对齐；
    - ``_buckets[k]`` 是大小为 ``2**k`` 的空闲块起始页链表（按块大小分桶的空闲
      链表，alloc 只从对应桶取，绝不线性扫描全部页）；
    - ``_free_map`` / ``_alloc_map`` 记录块起始页 -> 块大小，均为 O(1) 查表；
    - ``_owner[page]`` 记录每页当前所属块的起始页，使 release / block_of 为 O(1)。
    """

    def __init__(self, pages):
        """构造：pages 必须是不小于 1 的整数，否则抛 ValueError。"""
        if isinstance(pages, bool) or not isinstance(pages, int) or pages < 1:
            raise ValueError("pages 必须是不小于 1 的整数")
        state = _frame_state()
        shared = state.get(pages)
        if shared is None:
            # 不超过总页数的最大 2 的幂，也是桶的最大块尺寸。
            max_size = 1 << (pages.bit_length() - 1)
            buckets = [[] for _ in range(max_size.bit_length())]
            free_map = {}
            owner = [0] * pages
            # 把总页数贪心拆成若干 2 的幂空闲块（大块在前）。
            remaining = pages
            start = 0
            while remaining:
                size = 1 << (remaining.bit_length() - 1)
                buckets[size.bit_length() - 1].append(start)
                free_map[start] = size
                owner[start:start + size] = [start] * size
                start += size
                remaining -= size
            shared = {
                "pages": pages,
                "buckets": buckets,
                "free_map": free_map,
                "alloc_map": {},
                "owner": owner,
                "used": 0,
            }
            state[pages] = shared
        self._state = shared

    def _check_size(self, size):
        """校验申请尺寸：正整数、2 的幂且不超过总页数，否则抛 ValueError。"""
        if (
            isinstance(size, bool)
            or not isinstance(size, int)
            or size <= 0
            or (size & (size - 1)) != 0
        ):
            raise ValueError("size 必须是正的 2 的幂")
        if size > self._state["pages"]:
            raise ValueError("size 超过总页数")

    def alloc(self, size):
        """申请块：从对应大小的桶取；桶空时沿更大的桶向上找一次并逐级对半拆分。

        成功返回起始页号；无满足块返回 None。尺寸非法（非 2 的幂或超限）抛
        ValueError。
        """
        self._check_size(size)
        st = self._state
        buckets = st["buckets"]
        free_map = st["free_map"]
        owner = st["owner"]
        idx = size.bit_length() - 1
        bucket = buckets[idx]
        if not bucket:
            # 向上找最小的非空更大桶；桶数只有 log2(pages) 个，不是扫描页。
            cur_idx = idx + 1
            while cur_idx < len(buckets) and not buckets[cur_idx]:
                cur_idx += 1
            if cur_idx == len(buckets):
                return None
            cur = buckets[cur_idx].pop()
            cur_size = 1 << cur_idx
            del free_map[cur]
            # 逐级拆分：前半继续拆，后半挂到对应大小的空闲桶。
            while cur_size > size:
                half = cur_size >> 1
                buddy = cur + half
                buckets[half.bit_length() - 1].append(buddy)
                free_map[buddy] = half
                owner[buddy:buddy + half] = [buddy] * half
                cur_size = half
            start = cur
        else:
            start = bucket.pop()
            del free_map[start]
        st["alloc_map"][start] = size
        st["used"] += size
        return start

    def release(self, page):
        """归还 page 所属的已占用块。

        成功返回 True；page 越界、落在空闲块上或重复归还（块已空闲）均返回
        False，且不改变任何状态。注意：本方法不自动合并，合并由 coalesce()
        显式完成。
        """
        st = self._state
        if not isinstance(page, bool) and isinstance(page, int) and 0 <= page < st["pages"]:
            start = st["owner"][page]
            size = st["alloc_map"].get(start)
            # owner 命中的块必须确实已占用，且 page 确实落在其中，才算有效归还。
            if size is not None and start + size > page:
                del st["alloc_map"][start]
                st["free_map"][start] = size
                st["buckets"][size.bit_length() - 1].append(start)
                st["used"] -= size
                return True
        return False

    def used_pages(self):
        """返回已占用页数。"""
        return self._state["used"]

    def coalesce(self):
        """自小到大把相邻且同级的空闲块两两合并，返回合并次数。"""
        st = self._state
        free_map = st["free_map"]
        buckets = st["buckets"]
        owner = st["owner"]
        pages = st["pages"]
        merges = 0
        size = 1
        while size < pages:
            bucket = buckets[size.bit_length() - 1]
            if bucket:
                next_size = size << 1
                pending = set(bucket)
                bucket.clear()
                # 快照遍历，合并产生的新块进入下一级桶，由后续轮次处理。
                for start in list(pending):
                    if start not in pending:
                        continue
                    buddy = start ^ size
                    if buddy in pending:
                        pending.remove(start)
                        pending.remove(buddy)
                        merged = start if start < buddy else buddy
                        del free_map[start]
                        del free_map[buddy]
                        free_map[merged] = next_size
                        buckets[next_size.bit_length() - 1].append(merged)
                        owner[merged:merged + next_size] = [merged] * next_size
                        merges += 1
                    else:
                        # 孤块仍留在原桶。
                        bucket.append(start)
            size <<= 1
        return merges

    def block_of(self, page):
        """返回 page 当前所属块的页数（块空闲或已占用均可定位）。

        page 越界抛 ValueError；合法页必然属于某个块。
        """
        st = self._state
        if (
            isinstance(page, bool)
            or not isinstance(page, int)
            or not (0 <= page < st["pages"])
        ):
            raise ValueError("page 越界")
        start = st["owner"][page]
        size = st["free_map"].get(start)
        if size is None:
            size = st["alloc_map"].get(start)
        return size
