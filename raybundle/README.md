# raybundle

## 题面（可直接粘贴）

相邻像素的射线常常穿过同一批节点，打包遍历能省掉重复判断。构造参数 boxes 是叶子包围盒列表，每盒 (x0, y0, x1, y1) 必须满足 x0<x1 且 y0<y1，否则抛 ValueError。trace(packet) 接受长度恰为 4 的射线列表，返回每条命中的叶下标（未命中为 -1）；visited() 返回上一次 trace 访问的节点数；bundle_hit() 返回四条是否命中同一叶；packets() 返回累计包数。边界：射线方向两分量同时为零、packet 长度不是 4、包围盒退化或反序、空 boxes 列表，都要给出确定行为；其中前三者抛 ValueError，空 boxes 时 trace 返回四个 -1。硬性能：四百个叶盒上连续处理一万个包总耗时不超过 300 毫秒；朴素做法对四条射线各跑完整遍历，必然超时。结构性要求：必须维护「包内共享节点栈」，在第一条不共享的射线处收缩，不得对每条射线独立遍历。 工作目录为仓库内的 raybundle/。 验收：cd raybundle && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd raybundle && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图形渲染
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
