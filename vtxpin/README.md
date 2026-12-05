# vtxpin

## 题面（可直接粘贴）

顶点缓存里有一批关键顶点不能丢：它们占着槽位，驱逐只能动其余部分。构造参数 size 为不小于 1 的整数槽数，policy 只接受 fifo 与 lru，否则抛 ValueError。pin(v) 固定顶点返回是否成功；feed(indices) 喂入非负整数序列返回本次 (命中, 缺失)；hits() 与 misses() 返回累计；occupancy() 返回占用槽数。边界：索引为负、索引为布尔、size 为 0、policy 非法、重复 pin、pin 已满后再 pin，都要给出确定行为；其中前四类抛 ValueError，重复 pin 返回 False，pin 已满返回 False。硬性能：二十万索引一次 feed 总耗时不超过 250 毫秒；朴素做法每次重扫历史索引，必然超时。结构性要求：必须维护「槽位环 + 顶点定位表 + 固定位图」三张结构，feed 每次只允许常数次改动。领域约束：被 pin 的顶点在任何驱逐下都不得失效；当固定数达到 size 时，feed 新顶点必须抛 ValueError 而不是驱逐。 工作目录为仓库内的 vtxpin/。 验收：cd vtxpin && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd vtxpin && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图形渲染
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
