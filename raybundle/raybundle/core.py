"""相邻像素的射线常常穿过同一批节点，打包遍历能省掉重复判断。构造参数 boxes 是叶子包围盒列表，每盒 (x0, y0, x1, y1) 必须满足 x0<x1 且 y0<y1，否则抛 ValueError。trace(packet) 接受长度恰为 4 的射线列表，返回每条命中的叶下标"""


class RayBundle:
    """相邻像素的射线常常穿过同一批节点，打包遍历能省掉重复判断。构造参数 boxes 是叶子包围盒列表，每盒 (x0, y0, x1, y1) 必须满足 x0<x1 且 y0<y1，否则抛 ValueError。trace(packet) 接受长度恰为 4 的射线列表，返回每条命中的叶下标"""

    def __init__(self, boxes):
        """构造"""
        raise NotImplementedError

    def trace(self, packet):
        """包遍历"""
        raise NotImplementedError

    def visited(self):
        """访问节点"""
        raise NotImplementedError

    def bundle_hit(self):
        """是否同叶"""
        raise NotImplementedError

    def packets(self):
        """包数"""
        raise NotImplementedError

