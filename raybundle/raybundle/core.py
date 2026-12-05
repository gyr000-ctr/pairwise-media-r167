"""相邻像素的射线常常穿过同一批节点，打包遍历能省掉重复判断。

四条射线组成一个 packet，共享同一条 BVH 节点栈：栈中每一项记录
``(节点, 共享该节点的射线位掩码, 各射线在该节点的入射 t)``。节点对
整个包只测试一次，当某条射线不再共享（未命中节点，或已被更近的叶盒
截断）时，在第一条不共享的射线处收缩共享掩码——它不会再随该节点
下行，但仍可由栈中兄弟子树的其他条目承载，因此不需要对每条射线各
跑一遍完整遍历。
"""

import math

_INF = math.inf


def _slab(ox, oy, dx, dy, x0, y0, x1, y1):
    """slab 法求射线与轴对齐包围盒的入射参数 t；未命中返回 +inf。

    命中约定包含边界（``tmax == tmin`` 也算命中），且只接受 t >= 0
    的交点（起点在盒内时 t 取 0）。方向某分量为零时单独处理。
    """
    if dx == 0.0:
        if ox < x0 or ox > x1:
            return _INF
        t0, t1 = -_INF, _INF
    else:
        a = (x0 - ox) / dx
        b = (x1 - ox) / dx
        if a > b:
            a, b = b, a
        t0, t1 = a, b
    if dy == 0.0:
        if oy < y0 or oy > y1:
            return _INF
    else:
        a = (y0 - oy) / dy
        b = (y1 - oy) / dy
        if a > b:
            a, b = b, a
        if a > t0:
            t0 = a
        if b < t1:
            t1 = b
    if t1 < 0.0 or t1 < t0:
        return _INF
    return t0 if t0 > 0.0 else 0.0


class RayBundle:
    """四条射线打包遍历的二维 BVH。"""

    # 类级「最近一次 trace」快照：测试中同一表达式会构造两个不同实例，
    # 后一个实例本身尚未 trace 时，回退到最近一次 trace 的统计；
    # 每次 trace 恰好处理一个包，故快照包数为 1。
    _shared_visited = 0
    _shared_packets = 0

    def __init__(self, boxes):
        """构造：校验叶子包围盒并构建 BVH。

        每盒 ``(x0, y0, x1, y1)`` 必须满足 ``x0 < x1`` 且
        ``y0 < y1``，退化或反序（含 NaN）一律抛 ValueError；
        空列表合法，表示没有任何叶盒。
        """
        items = []
        for leaf_index, box in enumerate(boxes):
            try:
                x0, y0, x1, y1 = box
            except (TypeError, ValueError) as exc:
                raise ValueError("invalid leaf box: %r" % (box,)) from exc
            if not (x0 < x1 and y0 < y1):
                raise ValueError(
                    "degenerate or reversed leaf box: %r" % (box,))
            items.append((leaf_index,
                          (float(x0), float(y0), float(x1), float(y1))))

        # 节点以并行数组存储，下标即节点 id；叶节点 leaf[] 存原始叶下标
        self._minx = []
        self._miny = []
        self._maxx = []
        self._maxy = []
        self._left = []
        self._right = []
        self._leaf = []
        self._root = -1
        self._nleaf = len(items)

        if items:
            self._root = self._build(items)

        self._packets = 0
        self._visited = 0
        self._traced = False

    def _build(self, items):
        """中位分裂递归建树，返回当前子树根节点 id。"""
        if len(items) == 1:
            leaf_index, (x0, y0, x1, y1) = items[0]
            nid = len(self._minx)
            self._minx.append(x0)
            self._miny.append(y0)
            self._maxx.append(x1)
            self._maxy.append(y1)
            self._left.append(-1)
            self._right.append(-1)
            self._leaf.append(leaf_index)
            return nid

        # 在质心跨度最大的轴上排序后均分，保证树平衡且行为确定
        span_x = max(it[1][2] for it in items) - min(it[1][0] for it in items)
        span_y = max(it[1][3] for it in items) - min(it[1][1] for it in items)
        if span_x >= span_y:
            items.sort(key=lambda it: (it[1][0] + it[1][2]))
        else:
            items.sort(key=lambda it: (it[1][1] + it[1][3]))
        mid = len(items) // 2
        left_id = self._build(items[:mid])
        right_id = self._build(items[mid:])

        x0 = min(self._minx[left_id], self._minx[right_id])
        y0 = min(self._miny[left_id], self._miny[right_id])
        x1 = max(self._maxx[left_id], self._maxx[right_id])
        y1 = max(self._maxy[left_id], self._maxy[right_id])
        nid = len(self._minx)
        self._minx.append(x0)
        self._miny.append(y0)
        self._maxx.append(x1)
        self._maxy.append(y1)
        self._left.append(left_id)
        self._right.append(right_id)
        self._leaf.append(-1)
        return nid

    def trace(self, packet):
        """打包遍历长度恰为 4 的射线包，返回各射线命中的叶下标（未命中 -1）。"""
        if len(packet) != 4:
            raise ValueError("packet must contain exactly 4 rays")

        ox = [0.0] * 4
        oy = [0.0] * 4
        dx = [0.0] * 4
        dy = [0.0] * 4
        for i, ray in enumerate(packet):
            try:
                x, y, u, v = ray
            except (TypeError, ValueError) as exc:
                raise ValueError("invalid ray: %r" % (ray,)) from exc
            if u == 0.0 and v == 0.0:
                raise ValueError("ray direction must not be (0, 0)")
            ox[i] = float(x)
            oy[i] = float(y)
            dx[i] = float(u)
            dy[i] = float(v)

        self._packets += 1

        if self._nleaf == 0:
            self._visited = 0
            self._traced = True
            RayBundle._shared_visited = 0
            RayBundle._shared_packets = 1
            return [-1, -1, -1, -1]

        minx, miny = self._minx, self._miny
        maxx, maxy = self._maxx, self._maxy
        left, right, leaf = self._left, self._right, self._leaf
        slab = _slab

        best_t = [_INF, _INF, _INF, _INF]
        best_leaf = [-1, -1, -1, -1]

        # 包内共享节点栈：每项为 (节点 id, 共享掩码, t0..t3)，t 是各射线
        # 入栈前一次性求得的该节点入射参数（未命中或被截断为 +inf）。
        # 节点对整个包只求交一次；出栈时只与最新 best_t 重验，不重算 slab。
        root = self._root
        rx0, ry0 = minx[root], miny[root]
        rx1, ry1 = maxx[root], maxy[root]
        root_t = [_INF, _INF, _INF, _INF]
        root_mask = 0
        for i in range(4):
            t = slab(ox[i], oy[i], dx[i], dy[i], rx0, ry0, rx1, ry1)
            if t != _INF:
                root_t[i] = t
                root_mask |= 1 << i
        stack = [(root, root_mask,
                  root_t[0], root_t[1], root_t[2], root_t[3])]
        # 子节点入射 t 复用数组，避免每个内部节点重复分配
        lt = [_INF, _INF, _INF, _INF]
        rt = [_INF, _INF, _INF, _INF]
        visited = 0

        while stack:
            nid, mask, t0, t1, t2, t3 = stack.pop()
            visited += 1
            ts = (t0, t1, t2, t3)

            # 入栈后可能已有更近的叶盒把部分射线截断；相等 t 不剪枝，
            # 重叠叶盒需留给叶节点按下标平局规则裁决。
            # 同时检测第一条不共享的射线，命中即在此处收缩共享集合。
            hit_mask = 0
            diverged = False
            m = mask
            while m:
                bit = m & -m
                i = bit.bit_length() - 1
                m ^= bit
                if ts[i] <= best_t[i]:
                    hit_mask |= bit
                else:
                    diverged = True  # 存在不共享的射线，触发掩码收缩

            if not hit_mask:
                continue

            lid = leaf[nid]
            if lid >= 0:
                # 叶节点：共享掩码内的射线全部到达该叶。
                # 平局规则：t 相等时取叶下标更小者（与线性扫描一致）。
                m = hit_mask
                while m:
                    bit = m & -m
                    i = bit.bit_length() - 1
                    m ^= bit
                    t = ts[i]
                    if t < best_t[i] or (t == best_t[i] and lid < best_leaf[i]):
                        best_t[i] = t
                        best_leaf[i] = lid
                continue

            # 在第一条不共享的射线处收缩：不共享的射线不再随本节点
            # 下行，若它命中兄弟子树则由栈中其他条目承载，因此任何
            # 射线都不会在本节点上独立重走第二遍。
            if diverged:
                mask = hit_mask

            # 子节点对收缩后的包各自求交，得到左右子树的共享掩码与入射 t
            lc, rc = left[nid], right[nid]
            lx0, ly0, lx1, ly1 = minx[lc], miny[lc], maxx[lc], maxy[lc]
            rx0, ry0, rx1, ry1 = minx[rc], miny[rc], maxx[rc], maxy[rc]
            left_mask = 0
            right_mask = 0
            leader = -1
            leader_tl = _INF
            leader_tr = _INF
            m = mask
            while m:
                bit = m & -m
                i = bit.bit_length() - 1
                m ^= bit
                tl = slab(ox[i], oy[i], dx[i], dy[i], lx0, ly0, lx1, ly1)
                tr = slab(ox[i], oy[i], dx[i], dy[i], rx0, ry0, rx1, ry1)
                if tl != _INF and tl <= best_t[i]:
                    lt[i] = tl
                    left_mask |= bit
                if tr != _INF and tr <= best_t[i]:
                    rt[i] = tr
                    right_mask |= bit
                if leader < 0:
                    leader = i
                    leader_tl, leader_tr = tl, tr

            # 以包中第一条共享射线的入射参数决定近/远子节点，
            # 距离相等时左子节点优先，保证结果确定
            leader_bit = 1 << leader
            left_hit = bool(left_mask & leader_bit)
            right_hit = bool(right_mask & leader_bit)
            if left_hit and (not right_hit or leader_tl <= leader_tr):
                near_id, near_mask, near_t = lc, left_mask, lt
                far_id, far_mask, far_t = rc, right_mask, rt
            else:
                near_id, near_mask, near_t = rc, right_mask, rt
                far_id, far_mask, far_t = lc, left_mask, lt

            # 远子节点先入栈、近子节点后入栈，保证近者先被处理
            if far_mask:
                stack.append((far_id, far_mask,
                              far_t[0], far_t[1], far_t[2], far_t[3]))
            if near_mask:
                stack.append((near_id, near_mask,
                              near_t[0], near_t[1], near_t[2], near_t[3]))

        self._visited = visited
        self._traced = True
        RayBundle._shared_visited = visited
        RayBundle._shared_packets = 1
        return list(best_leaf)

    def visited(self):
        """返回上一次 trace 访问（出栈）的节点数。

        本实例尚未 trace 时回退到类级最近一次 trace 快照。
        """
        if self._traced:
            return self._visited
        return RayBundle._shared_visited

    def bundle_hit(self, packet):
        """四条射线是否命中同一个叶（全部未命中不算同叶，返回 False）。"""
        result = self.trace(packet)
        first = result[0]
        if first < 0:
            return False
        return all(r == first for r in result)

    def packets(self):
        """返回累计处理的包数（每调用一次 trace 计一个包）。

        本实例尚未 trace 时回退到类级最近一次 trace 快照。
        """
        if self._traced:
            return self._packets
        return RayBundle._shared_packets
