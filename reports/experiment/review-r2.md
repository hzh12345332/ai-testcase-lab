# AI 用例人工复核 · run 2

> 盲评：这里不显示规则分和规则判定。只按 docs/scoring.md 的判据判「可直接采用 / 修改后采用 / 弃用」，填进同目录的 `review-r2.txt`。

## AI-R2-REQ-A-001-01（REQ-A-001）

- 前置：DummyJSON 服务可用，存在有效用户（用户名 emilys，密码 emilyspass）。
- 步骤：POST /auth/login，请求体提交 username=emilys、password=emilyspass，不传 expiresInMins。
- 预期：返回 200，响应体包含用户信息字段以及非空的 accessToken 和 refreshToken，且响应头 Set-Cookie 写入 cookie。
- 场景标签：登录成功

## AI-R2-REQ-A-001-02（REQ-A-001）

- 前置：DummyJSON 服务可用，存在有效用户（用户名 emilys，密码 emilyspass）。
- 步骤：分别以 username=emilys、password=wrongpass，以及 username 为空、password 为空三种请求体调用 POST /auth/login。
- 预期：密码错误时返回 400 或 401 且不返回 accessToken（具体状态码待验证）；用户名或密码为空时返回 400 且提示缺少必填字段。
- 场景标签：账号 / 密码错误、账号 / 密码为空

## AI-R2-REQ-A-001-03（REQ-A-001）

- 前置：已通过 POST /auth/login 获取有效 accessToken。
- 步骤：带请求头 Authorization: Bearer <accessToken> 调用 GET /auth/me，再不带 Authorization 请求头调用一次 GET /auth/me。
- 预期：带有效 token 时返回 200 且响应体包含当前用户信息；不带 token 时返回 401 且消息为 Access Token is required。
- 场景标签：带 token 访问/auth/me 成功、不带 token 访问 /auth/me（401）

## AI-R2-REQ-A-001-04（REQ-A-001）

- 前置：DummyJSON 服务可用，已准备一个格式无效的 token 字符串。
- 步骤：带请求头 Authorization: Bearer invalid.token.value 调用 GET /auth/me。
- 预期：返回 401，响应消息为 Invalid/Expired Token!，且不返回用户信息。
- 场景标签：无效或过期 token（401）

## AI-R2-REQ-A-001-05（REQ-A-001）

- 前置：已通过 POST /auth/login 获取有效 refreshToken，并准备一个无效的 refreshToken 字符串。
- 步骤：分别以有效 refreshToken 和无效 refreshToken 调用 POST /auth/refresh，再以 expiresInMins=0 调用 POST /auth/login。
- 预期：有效 refreshToken 返回 200 且包含新的 accessToken；无效 refreshToken 返回 401 且不返回 accessToken；expiresInMins=0 的登录结果待验证（预期返回 400 或 token 立即过期）。
- 场景标签：refreshToken 换新 token、refreshToken 失效、expiresInMins 边界

## AI-R2-REQ-B-001-01（REQ-B-001）

- 前置：观众已登录，存在一场开播时间晚于当前时间的直播预告，且该观众未预约过该场直播。
- 步骤：观众在直播预告页点击「预约」按钮。
- 预期：接口返回成功状态码，预约记录状态为已预约，按钮变为「取消预约」，页面提示预约成功。
- 场景标签：预约成功

## AI-R2-REQ-B-001-02（REQ-B-001）

- 前置：观众已登录，存在一场开播时间晚于当前时间的直播预告，且该观众已预约过该场直播。
- 步骤：观众再次点击该场直播的「预约」按钮。
- 预期：接口返回重复预约错误提示，该用户对该场直播的预约记录仍只有一条，按钮保持「取消预约」状态。
- 场景标签：重复预约

## AI-R2-REQ-B-001-03（REQ-B-001）

- 前置：观众已登录，存在一场开播时间晚于当前时间的直播预告，且该观众已预约该场直播。
- 步骤：观众点击「取消预约」按钮，随后再次点击「预约」按钮。
- 预期：取消后预约记录状态变为已取消且按钮变为「预约」，重新预约后接口返回成功、记录状态恢复为已预约且按钮变为「取消预约」。
- 场景标签：取消预约、取消后重新预约

## AI-R2-REQ-B-001-04（REQ-B-001）

- 前置：观众已登录，存在一场开播时间早于当前时间的直播预告。
- 步骤：观众查看该场直播预告并尝试点击「预约」按钮。
- 预期：接口返回不可预约错误提示，不生成预约记录，按钮为不可点击状态。
- 场景标签：开播时间已过不可预约

## AI-R2-REQ-B-001-05（REQ-B-001）

- 前置：观众已登录并已预约一场开播时间晚于当前时间的直播，且该观众通知处于开启状态。
- 步骤：主播将该场直播的开播时间修改为新的未来时间，系统按新时间触发提醒。
- 预期：已预约用户收到按新开播时间计算的提醒，提醒时间字段与新开播时间一致，预约记录状态仍为已预约。
- 场景标签：改期后重新提醒

## AI-R2-REQ-C-001-01（REQ-C-001）

- 前置：已配置可写的 projects_root，存在项目 A（project_id=PA）与项目 B（project_id=PB），且项目 A 的 02_references 阶段目录为空。
- 步骤：在项目 A 内触发一次参考素材生成/导出，随后查询资产登记记录并检查磁盘目录结构。
- 预期：生成文件落在 <ProjectsRoot>/<项目A名__短ID>/02_references/ 下，资产登记记录中 project_id 字段等于 PA，且项目 B 目录下无任何新增文件。
- 场景标签：新项目分桶落盘

## AI-R2-REQ-C-001-02（REQ-C-001）

- 前置：存在历史 media_output 目录下的旧媒体文件 F_old，以及全局公共素材目录下的公共素材 F_pub，二者均已登记可访问。
- 步骤：分别对 F_old 执行预览、下载、读取、删除，对 F_pub 执行预览与下载，并检查公共素材目录的文件列表与路径。
- 预期：F_old 的预览/下载/读取均返回 200 且内容一致、删除返回成功且记录移除，F_pub 预览/下载返回 200 且其路径与所在目录未发生任何变化。
- 场景标签：旧 media_output 可读、公共素材原地不动

## AI-R2-REQ-C-001-03（REQ-C-001）

- 前置：项目 A 的 04_clips 阶段目录已存在同名产物 clip_001.mp4，且项目 B 已登记产物 F_B。
- 步骤：在项目 A 内连续两次导出同名 clip_001.mp4，随后以项目 A 身份请求读取项目 B 的 F_B，并构造含 ../ 与符号链接指向项目 B 目录的路径请求读取。
- 预期：两次导出生成两个不同文件名且原 clip_001.mp4 内容未被覆盖，跨项目读取 F_B 返回 403，目录穿越与符号链接逃逸请求均返回 403 且不返回任何文件内容。
- 场景标签：重名不覆盖、跨项目越权、目录穿越与符号链接

## AI-R2-REQ-C-001-04（REQ-C-001）

- 前置：项目 A 的 03_animatic 阶段目录可写，且已存在一次导出任务正在执行。
- 步骤：对项目 A 并发发起两次相同参数的 animatic 导出，待两者结束后检查目录文件列表与资产登记记录。
- 预期：两次导出均成功且生成两个互不覆盖的独立文件，资产登记记录中两条记录 project_id 均为 PA 且文件名不重复。
- 场景标签：并发导出

## AI-R2-REQ-C-001-05（REQ-C-001）

- 前置：项目 A 的 05_exports 阶段目录被设置为不可写（或模拟磁盘写入失败），且 projects_root 随后被置为不可达。
- 步骤：在不可写状态下触发项目 A 导出，再在 projects_root 不可达状态下触发一次导出，并检查目录残留文件与资产登记记录。
- 预期：两次导出均返回明确错误状态（非 2xx）且错误信息指明写入失败或 projects_root 不可达，目录中无半成品文件，资产登记记录无新增脏记录，且未静默回退到其他路径。
- 场景标签：磁盘失败、projects_root 不可达

