import jieba
import re

def tokenize(text: str):
    # 中英文打断
    text = re.sub(r"([a-zA-Z0-9])([\u4e00-\u9fff])", r"\1 \2", text)
    text = re.sub(r"([\u4e00-\u9fff])([a-zA-Z0-9])", r"\1 \2", text)

    words = jieba.lcut(text)

    return [w.strip().lower() for w in words if w.strip()]