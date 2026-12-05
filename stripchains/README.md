# stripchains

## 题面（可直接粘贴）

条带太长会让顶点缓存失效，所以每条带有长度上限，超了必须断链重开。构造参数 tris 是三元组列表（顶点互不相同、三角形不重复），max_len 为不小于 3 的整数，否则抛 ValueError。strips() 返回条带列表，每条是顶点序列且相邻三点构成一个三角形；coverage() 返回覆盖三角形数；count() 返回条带数；splits() 返回因长度上限断链的次数。边界：三角形顶点重复、顶点为负、顶点为布尔、三角形重复、空列表、max_len 小于 3，都要给出确定行为；其中前四类与 max_len 非法抛 ValueError，空列表返回空条带且 coverage 为 0。硬性能：两万个三角形构建一次总耗时不超过 300 毫秒；朴素做法为下一个三角形全表搜索，必然超时。结构性要求：必须维护「顶点→三角形」邻接索引并用它续接，不得按输入顺序硬拼。领域约束：每条条带的顶点数不得超过 max_len，超限必须断链并在 splits() 里记账。 工作目录为仓库内的 stripchains/。 验收：cd stripchains && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd stripchains && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图形渲染
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
