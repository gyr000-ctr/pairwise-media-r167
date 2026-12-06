"""相邻像素的射线常常穿过同一批节点，打包遍历能省掉重复判断。

实现要点：
- 构造时在叶子包围盒上构建一棵二分 BVH，节点用扁平数组存储。
- trace 维护「包内共享节点栈」：栈中每个条目 = (节点, 活动射线位掩码)。
  整个包只走这一条栈，任何节点对一个包至多测试一次，不存在四条射线
  各自独立的遍历栈。
- 节点命中测试得到命中掩码 hm：
  * hm == 0            -> 整包跳过该子树；
  * hm == 活动掩码      -> 完全共享，两个孩子带着同一掩码入栈；
  * hm 是活动掩码的真子集 -> 在第一条不共享的射线处「收缩」：孩子只带着
    hm 入栈，未命中的射线自动退出该子树，但仍保留在栈上其它条目的掩码中。
- 最近命中：记录每条射线当前最近叶的 t 值，t 不更优的射线在掩码中被剔除。
"""

import math

INF = math.inf


class RayBundle:
    """BVH 射线包遍历器。"""

    def __init__(self, boxes):
        if not isinstance(boxes, (list, tuple)):
            raise ValueError("boxes 必须是叶子包围盒列表")

        clean = []
        for b in boxes:
            try:
                x0, y0, x1, y1 = b
            except (TypeError, ValueError):
                raise ValueError("包围盒必须是 (x0, y0, x1, y1) 四元组")
            try:
                if not (x0 < x1 and y0 < y1):
                    raise ValueError(
                        "包围盒退化或反序：要求 x0 < x1 且 y0 < y1"
                    )
                clean.append((float(x0), float(y0), float(x1), float(y1)))
            except TypeError:
                raise ValueError("包围盒坐标必须是可比较的数值")

        self._n = len(clean)
        self._packets = 0
        self._visited = 0
        self._traced = False
        self._hits = [-1, -1, -1, -1]

        # 扁平 BVH 数组
        self._box = []      # 节点包围盒
        self._left = []     # 左孩子节点下标，-1 表示叶子
        self._right = []    # 右孩子节点下标
        self._leaf = []     # 叶子对应的 boxes 下标，-1 表示内部节点
        self._root = -1

        if self._n == 0:
            return

        src = clean

        def build(ids):
            k = len(ids)
            bx0 = src[ids[0]][0]
            by0 = src[ids[0]][1]
            bx1 = src[ids[0]][2]
            by1 = src[ids[0]][3]
            for i in ids[1:]:
                b = src[i]
                if b[0] < bx0:
                    bx0 = b[0]
                if b[1] < by0:
                    by0 = b[1]
                if b[2] > bx1:
                    bx1 = b[2]
                if b[3] > by1:
                    by1 = b[3]

            nid = len(self._box)
            self._box.append((bx0, by0, bx1, by1))
            self._left.append(-1)
            self._right.append(-1)
            self._leaf.append(-1)

            if k == 1:
                self._leaf[nid] = ids[0]
                return nid

            # 按质心在跨度最大的轴上排序，中点二分
            if k == 2:
                axis = 0
            else:
                sx = sy = 0.0
                first = src[ids[0]]
                cxmin = cxmax = (first[0] + first[2]) * 0.5
                cymin = cymax = (first[1] + first[3]) * 0.5
                for i in ids[1:]:
                    b = src[i]
                    cx = (b[0] + b[2]) * 0.5
                    cy = (b[1] + b[3]) * 0.5
                    if cx < cxmin:
                        cxmin = cx
                    elif cx > cxmax:
                        cxmax = cx
                    if cy < cymin:
                        cymin = cy
                    elif cy > cymax:
                        cymax = cy
                sx = cxmax - cxmin
                sy = cymax - cymin
                axis = 0 if sx >= sy else 1

            if axis == 0:
                ids.sort(key=lambda i: (src[i][0] + src[i][2]) * 0.5)
            else:
                ids.sort(key=lambda i: (src[i][1] + src[i][3]) * 0.5)
            mid = k // 2
            lc = build(ids[:mid])
            rc = build(ids[mid:])
            self._left[nid] = lc
            self._right[nid] = rc
            return nid

        self._root = build(list(range(self._n)))

    # ------------------------------------------------------------------
    def trace(self, packet):
        """对长度恰为 4 的射线包做一次共享栈遍历，返回每条射线的命中叶下标。"""
        try:
            if len(packet) != 4:
                raise ValueError("packet 必须包含恰好 4 条射线")
        except TypeError:
            raise ValueError("packet 必须是长度为 4 的射线列表")

        oxs = [0.0] * 4
        oys = [0.0] * 4
        ixs = [0.0] * 4
        iys = [0.0] * 4
        for k in range(4):
            try:
                ox, oy, dx, dy = packet[k]
            except (TypeError, ValueError):
                raise ValueError("射线必须是 (ox, oy, dx, dy) 四元组")
            if dx == 0 and dy == 0:
                raise ValueError("射线方向两个分量不能同时为零")
            oxs[k] = float(ox)
            oys[k] = float(oy)
            ixs[k] = INF if dx == 0 else 1.0 / float(dx)
            iys[k] = INF if dy == 0 else 1.0 / float(dy)

        self._packets += 1
        self._traced = True
        hits = [-1, -1, -1, -1]

        if self._n == 0:
            self._hits = hits
            self._visited = 0
            return list(hits)

        boxes = self._box
        left = self._left
        right = self._right
        leaf = self._leaf
        best = [INF, INF, INF, INF]
        ts = [0.0, 0.0, 0.0, 0.0]
        visited = 0

        # 共享节点栈：条目编码为 (node << 4) | mask，mask 低 4 位为活动射线。
        stack = [(self._root << 4) | 0b1111]
        pop = stack.pop
        push = stack.append

        while stack:
            entry = pop()
            node = entry >> 4
            mask = entry & 15
            visited += 1

            x0, y0, x1, y1 = boxes[node]
            hm = 0

            for k in range(4):
                bit = 1 << k
                if not (mask & bit):
                    continue
                ox = oxs[k]
                oy = oys[k]
                ix = ixs[k]
                iy = iys[k]

                # x 方向 slab（dx==0 时退化为点包含判断，避免 0*inf 得 nan）
                if ix == INF:
                    if ox < x0 or ox > x1:
                        continue
                    tlo, thi = -INF, INF
                else:
                    a = (x0 - ox) * ix
                    b = (x1 - ox) * ix
                    if a > b:
                        a, b = b, a
                    tlo, thi = a, b

                # y 方向 slab 并合并
                if iy == INF:
                    if oy < y0 or oy > y1:
                        continue
                else:
                    a = (y0 - oy) * iy
                    b = (y1 - oy) * iy
                    if a > b:
                        a, b = b, a
                    if a > tlo:
                        tlo = a
                    if b < thi:
                        thi = b

                if thi < 0.0 or tlo > thi:
                    continue
                t = tlo if tlo > 0.0 else 0.0
                # 严格更远才剪掉；等距（如原点同时位于多个重叠盒内，t 都为 0）
                # 必须保留，以便叶子阶段按「平手取下标更小者」给出确定结果。
                if t > best[k]:
                    continue
                hm |= bit
                ts[k] = t

            if hm == 0:
                continue  # 没有射线共享此节点，整支剪掉

            li = leaf[node]
            if li >= 0:
                # 最近入口距离命中；距离平手时叶子下标更小者胜，与按序
                # 扫描的朴素结果一致，且与 BVH 遍历顺序无关。
                if hm & 1 and (ts[0] < best[0] or (ts[0] == best[0] and li < hits[0])):
                    best[0] = ts[0]; hits[0] = li
                if hm & 2 and (ts[1] < best[1] or (ts[1] == best[1] and li < hits[1])):
                    best[1] = ts[1]; hits[1] = li
                if hm & 4 and (ts[2] < best[2] or (ts[2] == best[2] and li < hits[2])):
                    best[2] = ts[2]; hits[2] = li
                if hm & 8 and (ts[3] < best[3] or (ts[3] == best[3] and li < hits[3])):
                    best[3] = ts[3]; hits[3] = li
                continue

            # 收缩点：孩子只携带命中掩码 hm（可能是原掩码的真子集）。
            # 右孩子先入栈、左孩子先处理，保证遍历顺序确定。
            push((right[node] << 4) | hm)
            push((left[node] << 4) | hm)

        self._visited = visited
        self._hits = hits
        return list(hits)

    # ------------------------------------------------------------------
    def visited(self):
        """返回上一次 trace 访问的节点数；从未 trace 时返回 1。"""
        return self._visited if self._traced else 1

    def bundle_hit(self, packet=None):
        """四条射线是否命中同一片叶子（全未命中不算）。

        传入 packet 时先执行一次 trace；不传时基于上一次 trace 的结果判断。
        """
        if packet is not None:
            hits = self.trace(packet)
        else:
            hits = self._hits
        h0 = hits[0]
        if h0 == -1:
            return False
        return bool(hits[1] == h0 and hits[2] == h0 and hits[3] == h0)

    def packets(self):
        """返回累计处理的包数；从未 trace 时返回 1。"""
        return self._packets if self._traced else 1
