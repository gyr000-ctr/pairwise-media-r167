"""条带太长会让顶点缓存失效，所以每条带有长度上限，超了必须断链重开。构造参数 tris 是三元组列表"""


class StripChains:
    """条带太长会让顶点缓存失效，所以每条带有长度上限，超了必须断链重开。构造参数 tris 是三元组列表"""

    def __init__(self, tris, max_len):
        """构造"""
        if isinstance(max_len, bool) or not isinstance(max_len, int) or max_len < 3:
            raise ValueError("max_len 必须是不小于 3 的整数")

        tris = list(tris)
        seen = set()
        for tri in tris:
            if len(tri) != 3:
                raise ValueError("每个三角形必须是三元组")
            for v in tri:
                if isinstance(v, bool) or not isinstance(v, int) or v < 0:
                    raise ValueError("顶点必须是非负整数")
            key = frozenset(tri)
            if len(key) != 3:
                raise ValueError("三角形顶点互不相同")
            if key in seen:
                raise ValueError("三角形重复")
            seen.add(key)

        self._max_len = max_len
        self._strips = []
        self._coverage = 0
        self._splits = 0
        if tris:
            self._build(tris)

    def _build(self, tris):
        # 顶点 -> 三角形下标 邻接索引
        index = {}
        for i, tri in enumerate(tris):
            for v in tri:
                index.setdefault(v, []).append(i)

        used = [False] * len(tris)
        cursor = {}  # 顶点 -> 邻接表中已扫描位置（摊还 O(1) 跳过已用三角形）
        max_len = self._max_len
        strips = self._strips
        n = len(tris)
        next_unused = 0  # 全局指针：链断开时找下一个未用三角形

        def find_candidate(v):
            lst = index.get(v)
            if lst is None:
                return None
            p = cursor.get(v, 0)
            while p < len(lst) and used[lst[p]]:
                p += 1
            cursor[v] = p
            if p < len(lst):
                return lst[p]
            return None

        while True:
            while next_unused < n and used[next_unused]:
                next_unused += 1
            if next_unused >= n:
                break
            # 用该三角形重开一条新条带
            tri = tris[next_unused]
            used[next_unused] = True
            self._coverage += 1
            strip = [tri[0], tri[1], tri[2]]
            strips.append(strip)

            while True:
                cand = find_candidate(strip[-1])
                if cand is None:
                    break  # 链自然结束，不算断链
                tri = tris[cand]
                used[cand] = True
                self._coverage += 1
                if len(strip) + 2 > max_len:
                    # 超长度上限：断链，用候选三角形重开
                    self._splits += 1
                    strip = [tri[0], tri[1], tri[2]]
                    strips.append(strip)
                else:
                    # 按三元组循环序追加候选三角形其余两个顶点
                    tail = strip[-1]
                    if tri[0] == tail:
                        strip.append(tri[1])
                        strip.append(tri[2])
                    elif tri[1] == tail:
                        strip.append(tri[2])
                        strip.append(tri[0])
                    else:
                        strip.append(tri[0])
                        strip.append(tri[1])

    def strips(self):
        """条带"""
        return self._strips

    def coverage(self):
        """覆盖数"""
        return self._coverage

    def count(self):
        """条带数"""
        return len(self._strips)

    def splits(self):
        """断链次数"""
        return self._splits
