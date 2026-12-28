"""按问题中的连续字符对计算覆盖率，每篇文档只返回最相关的片段。"""
import heapq
import re
import unicodedata


def normalize(text):
    return unicodedata.normalize("NFKC", text).casefold()


def terms(text):
    tokens = set()
    for word in re.findall(r"[一-鿿]+|[a-z0-9]+", normalize(text)):
        if word.isascii() or len(word) == 1:
            tokens.add(word)
        else:
            tokens.update(word[i:i+2] for i in range(len(word)-1))
    return tokens


def fragments(body):
    # 保留同一组问答，分隔无关的参数行。超长段落用重叠窗口避免漏掉跨界词。
    for paragraph in re.split(r"\n(?!答[：:])", body):
        paragraph = paragraph.strip()
        for start in range(0, len(paragraph), 160):
            end = start + 240
            yield ("…" if start else "") + paragraph[start:end] + ("…" if end < len(paragraph) else "")
            if end >= len(paragraph):
                break


def rank(query, rows):
    phrase = normalize(query)
    keywords = terms(re.sub(r"这款|请问|是多少|多久|多长时间|怎么样|如何|什么|[的了吗呢？?]", " ", phrase))
    if not terms(query):
        return []

    def matches():
        for row in rows:
            title = normalize(row["title"])
            title_terms = terms(title)
            body = row["content"]
            best = 0
            for piece in fragments(body):
                text = normalize(piece)
                if phrase in text:
                    score = 1.0
                elif phrase in title:
                    score = 0.95
                elif keywords and len(phrase) > 1:
                    found = terms(text) & keywords
                    title_only = (keywords & title_terms) - found
                    score = (len(found) + 0.65 * len(title_only)) / len(keywords)
                else:
                    continue
                if score > best:
                    best = score
                    snippet = piece
                if best == 1:
                    break
            if best >= 0.2:
                yield {**row, "score": round(best, 2), "snippet": snippet}

    return heapq.nlargest(20, matches(), key=lambda item: (item["score"], item["updatedAt"], item["id"]))
