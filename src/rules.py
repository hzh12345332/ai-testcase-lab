import re

WEIGHTS = {"validity": 0.4, "executable": 0.3, "coverage": 0.3}
SIM_THRESHOLD = 0.85  # 待实验（12/28–29）：先沿用 scoring.md 的值

# 判据 → 可观察特征（规则 v0）
ACTION_RE = re.compile(r"点击|输入|提交|调用|调\s|打开|访问|请求|发送|选择|进入|删除|取消|修改|上传|\b(GET|POST|PUT|DELETE|PATCH)\b")
EXPECT_RE = re.compile(r"\b[1-5]\d\d\b|「[^」]+」|返回|含|变成|显示|出现|等于|列表")
BOUNDARY_RE = re.compile(r"重复|为空|非法|无效|过期|取消|并发|越权|重名|失败|重试|负数|不存在|已过|关闭|边界|超时|权限")
PRECOND_RE = re.compile(r"已|存在|有一场|账号|token|进入|登录|注册")
CHANNEL_RE = re.compile(r"网站内|站内信|短信|邮件|App|推送")
PATH_RE = re.compile(r"(?<![A-Za-z0-9_])/[A-Za-z][A-Za-z0-9_\-/]*")