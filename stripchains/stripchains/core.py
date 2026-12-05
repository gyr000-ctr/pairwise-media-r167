"""条带太长会让顶点缓存失效，所以每条带有长度上限，超了必须断链重开。构造参数 tris 是三元组列表"""


class StripChains:
    """条带太长会让顶点缓存失效，所以每条带有长度上限，超了必须断链重开。构造参数 tris 是三元组列表"""

    def __init__(self, tris, max_len):
        """构造"""
        raise NotImplementedError

    def strips(self):
        """条带"""
        raise NotImplementedError

    def coverage(self):
        """覆盖数"""
        raise NotImplementedError

    def count(self):
        """条带数"""
        raise NotImplementedError

    def splits(self):
        """断链次数"""
        raise NotImplementedError

