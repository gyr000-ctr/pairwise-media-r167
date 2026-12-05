"""条带链（triangle strip chains）。

条带太长会让顶点缓存失效，因此每条条带都有顶点数上限 ``max_len``：
续接时一旦再加入三角形就会超限，必须断链、记账一次 split，并从触发断链的
三角形重新开一条新条带。

续接严格沿「顶点 -> 三角形」邻接索引进行：当前条带的链界顶点查索引得到
包含它的候选三角形，绝不做下一个三角形的全表搜索。
"""


class StripChains:
    """三角形条带链构造器。

    构造参数 ``tris`` 是三元组列表，每个三角形的三个顶点互不相同、三角形
    彼此不重复；``max_len`` 是不小于 3 的整数。任一非法输入抛
    ``ValueError``（空列表合法，得到空条带且 coverage 为 0）。

    构建在构造期一次性完成，四个查询方法只是取回确定性结果，因此对同一组
    参数反复构造的实例行为完全一致。

    不变量：

    - ``self._vertex_tris`` 维护「顶点 -> 三角形下标列表」邻接索引，续接
      只通过它找候选；每个顶点的邻接表配有只进不退的扫描指针，整条索引
      在一次构建中被线性遍历（O(三角形数)），不存在全表搜索退化；
    - 每个三角形恰好被覆盖一次，``coverage() == len(tris)``；
    - 每条返回条带的顶点序列长度都不超过 ``max_len``；
    - 每发生一次因长度上限导致的断链重开，``splits()`` 恰好多一。
    """

    def __init__(self, tris, max_len):
        # max_len：非布尔的整数且 >= 3（bool 是 int 子类，必须先排除）。
        if isinstance(max_len, bool) or not isinstance(max_len, int) or max_len < 3:
            raise ValueError("max_len 必须是不小于 3 的整数")

        if not isinstance(tris, (list, tuple)):
            raise ValueError("tris 必须是三元组列表")

        triangles = []
        seen_triangles = set()
        for tri in tris:
            if not isinstance(tri, (list, tuple)) or len(tri) != 3:
                raise ValueError("每个三角形必须是含三个顶点的三元组")
            vertices = []
            for v in tri:
                # 顶点只接受非布尔整数：True/False 虽属于 int，语义上不是顶点编号。
                if isinstance(v, bool) or not isinstance(v, int) or v < 0:
                    raise ValueError("三角形顶点必须是非负整数，且不能是布尔值")
                vertices.append(v)

            a, b, c = vertices
            if a == b or b == c or a == c:
                raise ValueError("同一个三角形的三个顶点必须互不相同")

            # 三角形按顶点集合判重（与三元组书写顺序无关），覆盖完全相同的几何三角形。
            triangle_key = frozenset(vertices)
            if triangle_key in seen_triangles:
                raise ValueError("三角形重复")
            seen_triangles.add(triangle_key)

            # 保留输入三元组的原始书写顺序，供循环序对齐续接使用。
            triangles.append((a, b, c))

        self._max_len = max_len
        self._triangles = triangles
        n = len(triangles)

        # 结构性要求：维护「顶点 -> 三角形」邻接索引，并用它续接。
        vertex_tris = {}
        for i, (a, b, c) in enumerate(triangles):
            for v in (a, b, c):
                vertex_tris.setdefault(v, []).append(i)
        self._vertex_tris = vertex_tris

        used = bytearray(n)
        # 每个顶点在其邻接表中的扫描位置：已越过的表项都已消费，
        # 保证任意邻接表整体最多扫描一遍，避免高连接度输入下的重复扫描。
        cursor = {}

        def next_candidate(boundary_vertex):
            """返回包含链界顶点且尚未使用的下一个三角形下标；没有则 -1。"""
            candidates = vertex_tris.get(boundary_vertex)
            if candidates is None:
                return -1
            j = cursor.get(boundary_vertex, 0)
            while j < len(candidates):
                ti = candidates[j]
                if not used[ti]:
                    cursor[boundary_vertex] = j + 1
                    return ti
                j += 1
            cursor[boundary_vertex] = len(candidates)
            return -1

        strips = []
        splits = 0

        # 按输入顺序挑选未使用的三角形作为新条带的种子（确定性）。
        for seed in range(n):
            if used[seed]:
                continue

            strip = list(triangles[seed])
            used[seed] = 1

            while True:
                boundary = strip[-1]
                ti = next_candidate(boundary)
                if ti == -1:
                    break

                tri = triangles[ti]
                # boundary 必在 tri 中（它来自该顶点的邻接表）。以共享顶点为
                # 链界，按三元组循环顺序把其余两个顶点接到条带尾部——这样新接入
                # 的三角形正好落在条带末尾的连续三点上。
                k = tri.index(boundary)
                appended = (tri[(k + 1) % 3], tri[(k + 2) % 3])

                if len(strip) + len(appended) > max_len:
                    # 加入该三角形会突破长度上限：断链、记账，并用它重开新条带。
                    splits += 1
                    strips.append(strip)
                    strip = [tri[0], tri[1], tri[2]]
                    used[ti] = 1
                    continue

                strip.append(appended[0])
                strip.append(appended[1])
                used[ti] = 1

            strips.append(strip)

        self._strips = strips
        self._splits = splits
        self._coverage = n
        self._count = len(strips)

    def strips(self):
        """返回条带列表；每条是顶点序列，长度不超过构造时的 max_len。"""
        return self._strips

    def coverage(self):
        """返回被条带覆盖的三角形数（本构建中即输入三角形总数）。"""
        return self._coverage

    def count(self):
        """返回条带数。"""
        return self._count

    def splits(self):
        """返回因长度上限而断链重开的次数。"""
        return self._splits
