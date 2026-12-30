from io import BytesIO
from pathlib import Path
from zipfile import ZipFile

from fastapi import HTTPException


MAX_CHARS = 500_000


def extract(file):
    name = file.filename or ""
    ext = Path(name).suffix.lower()
    data = file.file.read(5 * 1024 * 1024 + 1)
    if len(data) > 5 * 1024 * 1024:
        raise HTTPException(422, f"{name} 超过 5 MB")
    try:
        if ext in (".docx", ".xlsx"):
            with ZipFile(BytesIO(data)) as archive:
                if sum(i.file_size for i in archive.infolist()) > 20 * 1024 * 1024:
                    raise ValueError()
        if ext == ".docx":
            from docx import Document
            doc = Document(BytesIO(data))
            lines = [p.text for p in doc.paragraphs]
            lines.extend(" ".join(c.text for c in row.cells) for table in doc.tables for row in table.rows)
            text = "\n".join(lines)
        elif ext == ".xlsx":
            from openpyxl import load_workbook
            book = load_workbook(BytesIO(data), read_only=True, data_only=True)
            try:
                lines = []
                for sheet in book:
                    if (sheet.max_row or 0) * (sheet.max_column or 0) > 100000:
                        raise ValueError()
                    for row in sheet.values:
                        lines.append(" ".join(str(c) for c in row if c is not None))
                text = "\n".join(lines)
            finally:
                book.close()
        elif ext in (".txt", ".csv", ".md"):
            text = data.decode("utf-8-sig")
        else:
            raise ValueError()
    except Exception as exc:
        raise HTTPException(422, f"{name} 解析失败，请检查文件格式、大小或 UTF-8 编码") from exc
    text = text.strip()
    if not text or "\x00" in text:
        raise HTTPException(422, f"{name} 正文为空或含有无效字符")
    if len(text) > MAX_CHARS:
        raise HTTPException(422, f"{name} 正文共 {len(text):,} 字符，超过 {MAX_CHARS:,} 字符限制")
    return Path(name).stem.strip()[:160] or "未命名文档", text
