# 项目 3 需求描述集

本文件人写；`python scripts/build_dataset.py` 把它解析成 `data/requirements.jsonl`。

=== REQ-A-001 ===
source_type: A
source_url: https://dummyjson.com/docs/auth
license: 公开文档
complexity: simple
scenario_tags: 登录成功, 账号 / 密码错误, 账号 / 密码为空, 带 token 访问/auth/me 成功, 不带 token 访问 /auth/me（401）, 无效或过期 token（401）, refreshToken 换新 token, refreshToken 失效, expiresInMins 边界
title: 用户登录与访问凭证

**角色**：DummyJSON 用户
**目标**：用用户名 + 密码登录拿到访问凭证，并用凭证访问需要登录的接口
**主流程**：1) POST /auth/login 提交 username、password（可选 expiresInMins，默认 60）；2) 成功返回用户信息 + accessToken + refreshToken（同时写 cookie）；3) 带 Authorization: Bearer <accessToken> 访问 GET /auth/me；4) 用 POST /auth/refresh + refreshToken 换新 accessToken
**业务规则**：用户名、密码必填；expiresInMins 可选，默认 60 分钟；accessToken 用于访问 /auth/me；refreshToken 仅用于换新 token；不传 refreshToken 时用 cookie 里的
**异常/边界**：用户名为空、密码为空、用户名或密码错误（文档未写 → 待验证）、不带 token 访问 /auth/me、token 无效/过期、refreshToken 无效/缺失、expiresInMins 取边界值（0 / 负数 / 很大）
**验收标准**：登录成功返回 200 + 用户信息与两个 token；带有效 token 调 /auth/me 返回用户信息；不带 token → 401（Access Token is required）；无效 token → 401（Invalid/Expired Token!）；/auth/refresh 用有效 refreshToken 返回新 accessToken

=== REQ-A-002 ===
source_type: A
source_url: https://dummyjson.com/docs/carts
license: 公开文档
complexity: simple
scenario_tags: 加购成功, 缺 userId, products 为空, quantity=0, quantity 为负数, 商品 id 不存在, 重复商品 id, total 金额计算, totalQuantity / totalProducts 统计, 不落库（模拟）
title: 添加购物车（模拟接口）

**角色**：购物车的调用方（前端/测试）
**目标**：给定 userId 和商品列表（id + quantity），返回一个新建的购物车对象
**主流程**：1) POST /carts/add 提交 userId 和 products（元素为 {id, quantity}）；2) 服务端按 id 找到商品信息；3) 返回新建的 cart（id 为新生成）
**业务规则**：模拟接口 —— 不会真正写入服务器，只返回新建的 cart；请求体 = userId + products 数组；products 元素 = {id, quantity}（文档文字写 productId、示例用 id → 待验证）；total 按 quantity 计算；响应含 total、discountedTotal、userId、totalProducts、totalQuantity
**异常/边界**：缺少 userId、缺少 products、products 为空数组、quantity=0、quantity 为负数、商品 id 不存在、重复商品 id（文档未写 → 待验证）；库存不足（文档未提 → 待验证）
**验收标准**：POST /carts/add 返回新 cart：id 为新值；products 每条带 id/title/price/quantity/total；total = Σ(price × quantity)；totalQuantity = Σquantity；totalProducts = 商品种类数

=== REQ-B-001 ===
source_type: B
source_url: 自撰（直播运营经验脱敏）
license: 自撰，脱敏
complexity: medium
scenario_tags: 预约成功, 重复预约, 取消预约, 取消后重新预约, 开播时间已过不可预约, 改期后重新提醒, 通知被关闭, 提醒发送失败重试, 主播取消直播
title: 直播间预约与开播提醒

**角色**：观众（预约方）、主播（开播方）
**目标**：观众可以预约一场直播，并在开播时收到提醒
**主流程**：1) 观众看到直播预告（标题、主播、开播时间）；2) 点击「预约」；3) 开播前 15 分钟 / 开播时收到提醒；4) 点击提醒进入直播间
**业务规则**：同一用户对同一场直播只能预约一次；可取消预约；直播已开始 / 已结束不能再预约；改期需重新提醒已预约用户；开播时间要能修改
**异常/边界**：重复预约、取消后再预约、开播时间已过、主播取消直播、通知被用户关闭、提醒发送失败需要重试
**验收标准**：预约/取消有明确提示与按钮状态；提醒按设定时间送达；预约状态与直播状态一致

=== REQ-C-001 ===
source_type: C
source_url: https://github.com/qinxuedong/Gods-Workbench/issues/1064
license: FSL-1.1-Apache-2.0（仓库 LICENSE）
complexity: complex
scenario_tags: 新项目分桶落盘, 旧 media_output 可读, 公共素材原地不动, 重名不覆盖, 跨项目越权, 目录穿越与符号链接, 并发导出, 磁盘失败, projects_root 不可达
title: 项目生成与导出媒体按项目目录分桶落盘

**角色**：本地创作者
**目标**：多项目并行时，项目生成的媒体按项目目录分桶落盘，能按项目打包/清理；旧的 media_output 数据仍可读可播
**主流程**：项目导出/生成媒体 → 写入 <ProjectsRoot>/<项目名__短ID>/<阶段子目录>（02_references / 03_animatic / 04_clips / 05_exports）→ 资产登记绑定 project_id → 在项目内预览/下载/播放
**业务规则**：按项目隔离；旧 media_output 历史文件继续可读可播可删；全局公共素材原地索引、不搬家；同项目重名/连续导出命名确定且防覆盖；只允许访问受管 projects_root 内已登记的项目产物
**异常/边界**：目标目录不可写/磁盘失败 → 明确报错、不写半文件、不登记脏资产；旧路径不 404/断链；目录穿越/符号链接逃逸/跨项目越权读取要被拦截；同项目并发导出不互相覆盖；projects_root 不可达时 fail-closed 报错（不静默回退）
**验收标准**：① 项目级媒体写入对应项目阶段子目录、绑定 project_id、重名不覆盖、不污染别的项目；② 旧 media_output 文件预览/下载/读取/删除全正常，公共素材原地不动；③ 越权/目录穿越/符号链接被拦截；④ 新增回归测试通过（按仓库约定）
