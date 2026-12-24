# data/ 数据集说明

## 1. 这个目录有什么

- `requirements.md` —— 人写的需求描述卡（数据源，手工维护）
- `requirements.jsonl` —— 脚本生成的机读数据（**不要手改**，后面代码读它）
- `sources.md` —— 来源 / 许可 / 脱敏记录

## 2. requirements.jsonl 字段表

| 字段 | 类型 | 说明 | 示例 |
| --- | --- | --- | --- |
| id | string | 需求 ID：REQ-<来源>-<3 位序号> | REQ-A-001 |
| source_type | A/B/C | 数据源类型 | A |
| source_url | string | 原始链接；自撰写「自撰（……脱敏）」 | https://... |
| license | string | 许可 / 公开说明 | 公开文档 / MIT |
| complexity | simple/medium/complex | 复杂度 | medium |
| scenario_tags | string[] | 这条需求要覆盖的具体场景清单（可逐条判断）；每条 4–10 个 | ["登录成功","账号/密码错误","账号/密码为空"] |
| title | string | 需求标题 | 用户登录与访问凭证 |
| text | string | 需求正文（6 段 Markdown） | **角色**：… |

## 3. 怎么加 / 改一条需求

1. 在 `requirements.md` 里贴一张卡（`=== REQ-X-NNN ===` + 头部 + 空行 + 正文 6 段）
2. 跑 `python scripts/build_dataset.py`
3. 看到 `OK: N 条需求 | 来源 … | 复杂度 …` 才算过；报错就按 `校验失败：` 的提示改
4. `requirements.md` 和 `requirements.jsonl` **一起提交**

## 4. 格式 & 校验规则（脚本会查）

- 卡的起始行必须长这样：`=== REQ-A/B/C-三位数字 ===`
- 头部 6 个字段必填：`source_type` `source_url` `license` `complexity` `scenario_tags` `title`
- 头部和正文之间**必须有一个空行**；正文不能为空
- `source_type` ∈ {A,B,C}；`complexity` ∈ {simple, medium, complex}
- `id` 不能重复；`scenario_tags` 用逗号分隔
- id 前缀必须与 `source_type` 一致；`scenario_tags` ≥ 2 个

## 5. 三类来源 & 复杂度口径

- A 公开接口文档 / B 熟悉业务（脱敏自撰）/ C 公开需求数据集（GitHub issue/README）
- simple = 单功能 CRUD；medium = 有状态流转/多步骤业务流；complex = 多角色/并发/权限/数据一致性
- 当前数据：4 条（A×2, B×1, C×1；simple×2, medium×1, complex×1）

## 6. 合规

- 不抓需要登录的平台数据、不用公司真实业务数据与代码；全部公开或脱敏
- 来源/许可/脱敏记录在 `sources.md`；引用公开内容用自己的话改写，不整段复制
