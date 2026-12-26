import re
from rules import ACTION_RE, EXPECT_RE, PRECOND_RE
from text_utils import norm

def executable(case):
    """维度二 可执行性：三要素齐吗？步骤是动作吗？前置/预期具体吗？"""
    pre, steps, exp = case["precondition"].strip(), case["steps"].strip(), case["expected"].strip()
    if not steps or not exp:
        return 0, "缺步骤或预期"
    if not ACTION_RE.search(steps):
        return 0, "步骤里没有可执行动作"
    pre_ok = bool(PRECOND_RE.search(pre)) and len(norm(pre)) >= 6
    step_ok = bool(re.search(r"「[^」]+」|[A-Za-z/]+", steps)) or len(norm(steps)) >= 8
    exp_ok = bool(EXPECT_RE.search(exp))
    if pre_ok and exp_ok:
        return (5 if step_ok else 4), "三要素齐全、预期可判定"
    if pre_ok:
        return 3, "预期只有方向，判不了过/不过"
    if exp_ok:
        return 2, "前置条件缺关键项"
    return 1, "前置和预期都得猜"