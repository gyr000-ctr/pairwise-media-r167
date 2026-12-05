# texcap

## 题面（可直接粘贴）

驻留还要分级封顶：高 LOD 不能无限堆，每级都有数量上限，且总字节不超水位。构造参数 budget 为正整数字节，reserve_ratio 为 [0,0.9] 内有限数，level_cap 为正整数，否则抛 ValueError。want(tex_id, lod) 登记返回是否已驻留，lod 取 0 到 8 的非布尔整数；bytes_of(tex_id, lod) 返回 1024 右移 lod 且不小于 1；evict() 按 LOD 从高到低整级淘汰直到 used() 不超水位且各级不超 level_cap，返回淘汰级数；resident() 按 tex_id 字典序返回 (tex_id, lod)；used() 返回驻留字节；level_count(lod) 返回该级驻留数。边界：tex_id 空串、lod 越界或为布尔、预算为 0、level_cap 为 0、未登记查字节、重复 want 同级，都要给出确定行为；其中前四类抛 ValueError，未登记抛 KeyError，重复 want 只累加需求。硬性能：五万次 want 与 evict 交替执行总耗时不超过 250 毫秒；朴素做法每次遍历全部驻留项，必然超时。结构性要求：必须维护「按 LOD 分桶的驻留索引 + 水位线 + 每级计数」三张结构，淘汰只整桶换出。领域约束：evict 之后每一级的 level_count 都不得超过 level_cap，且 used 严格不超过水位。 工作目录为仓库内的 texcap/。 验收：cd texcap && python -m pytest tests -q。 实现只允许使用 Python 标准库。

## 运行方式

```bash
cd texcap && python -m pytest tests -q
```

初始 15 failed（实现前）。仅使用 Python 标准库。

## 字段

- 所属领域：游戏、图形与多媒体
- 子方向：图形渲染
- 任务类型：Bugfix
- 语言/框架：Python 3, pytest
- 环境可复现等级：无外部依赖
