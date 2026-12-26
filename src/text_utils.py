import re

def norm(s):
    return re.sub(r"[\s，。；：、（）()「」“”\"'/,.;:!?\-]", "", s)


def bigrams(s):
    s = norm(s)
    return {s[i:i + 2] for i in range(len(s) - 1)}


def case_text(case):
    return " ".join(str(case.get(k, "")) for k in ("precondition", "steps", "expected"))


def similarity(a, b):
    """相似度 v0：用例正文（前置+步骤+预期）的字符 2-gram Jaccard。"""
    A, B = bigrams(case_text(a)), bigrams(case_text(b))
    return len(A & B) / len(A | B) if A | B else 0.0