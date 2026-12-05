"""阴影图集要成块分配，小块归还后还得能拼回大块，否则碎片会吃掉一半显存。构造参数 pages 为不小于 1 的整数总页数，否则抛 ValueError。alloc(size) 申请 2 的幂次大小的块并返回起始页号，无满足块返回 None；release(page) 归还该页所属块并返回是否成功；used_pages() 返回已占用页数；coalesce() 把相邻同级空闲块两两合并，返回合并次数；block_of(page) 返回该页所在空闲块页数。边界：size 不是 2 的幂、size 超过总页数、release 未占用的页、重复 release 同一页，都要给出确定行为；其中 size 非 2 的幂与超限抛 ValueError，未占用页 release 返回 False 且不改变状态。硬性能：十万次 alloc 与 release 交替执行总耗时不超过 250 毫秒；朴素做法每次扫描全部页，必然超时。结构性要求：必须维护「按块大小分桶的空闲链表」，alloc 只从对应桶取，不得线性扫描。"""


class ShadowPack:
    """阴影图集要成块分配，小块归还后还得能拼回大块，否则碎片会吃掉一半显存。构造参数 pages 为不小于 1 的整数总页数，否则抛 ValueError。alloc(size) 申请 2 的幂次大小的块并返回起始页号，无满足块返回 None；release(page) 归还该页所属块并返回是否成功；used_pages() 返回已占用页数；coalesce() 把相邻同级空闲块两两合并，返回合并次数；block_of(page) 返回该页所在空闲块页数。边界：size 不是 2 的幂、size 超过总页数、release 未占用的页、重复 release 同一页，都要给出确定行为；其中 size 非 2 的幂与超限抛 ValueError，未占用页 release 返回 False 且不改变状态。硬性能：十万次 alloc 与 release 交替执行总耗时不超过 250 毫秒；朴素做法每次扫描全部页，必然超时。结构性要求：必须维护「按块大小分桶的空闲链表」，alloc 只从对应桶取，不得线性扫描。"""

    def __init__(self, pages):
        """构造"""
        raise NotImplementedError

    def alloc(self, size):
        """申请块"""
        raise NotImplementedError

    def release(self, page):
        """归还"""
        raise NotImplementedError

    def used_pages(self):
        """已用页"""
        raise NotImplementedError

    def coalesce(self):
        """合并"""
        raise NotImplementedError

    def block_of(self, page):
        """块页数"""
        raise NotImplementedError

