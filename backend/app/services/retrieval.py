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


def windows(body):
    # 保留同一组问答，分隔无关的参数行。超长段落用重叠窗口避免漏掉跨界词。
    for paragraph in re.split(r"\n(?!答[：:])", body):
        paragraph = paragraph.strip()
        for start in range(0, len(paragraph), 160):
            end = start + 240
            yield ("…" if start else "") + paragraph[start:end] + ("…" if end < len(paragraph) else "")
            if end >= len(paragraph):
                break


def fragments(body):
    if not re.search(r"(?m)^ {0,3}#{1,6}[ \t]+", body):
        yield from windows(body)
        return
    headings, lines = [], []
    fence = None

    def flush():
        prefix = " › ".join(h for _, h in headings)
        paragraph = "\n".join(lines).strip()
        lines.clear()
        for piece in windows(paragraph):
            yield f"{prefix}\n{piece}" if prefix else piece

    for line in body.splitlines():
        marker = re.match(r"^ {0,3}(\x60{3,}|~{3,})", line)
        if marker:
            fence = None if fence == marker[1] else fence or marker[1]
        heading = None if fence else re.match(r"^ {0,3}(#{1,6})[ \t]+(.+)", line)
        if heading:
            yield from flush()
            depth = len(heading[1])
            headings = [(d, h) for d, h in headings if d < depth]
            headings.append((depth, heading[2].strip()[:80]))
        elif not line.strip() and not fence:
            yield from flush()
        else:
            lines.append(line)
    yield from flush()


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
