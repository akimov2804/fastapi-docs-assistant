import re
from dataclasses import dataclass

HEADING = re.compile(r"^(#{1,4})\s+(.*?)\s*(?:\{\s*#([\w-]+)\s*\})?\s*$")
# {* ../../docs_src/... *} - вставка кода из другого файла, в тексте от неё пользы нет
INCLUDE = re.compile(r"^\{\*.*\*\}\s*$")
FENCE = re.compile(r"^\s*(`{3,}|~{3,})")


@dataclass
class Chunk:
    heading: str
    anchor: str
    body: str


def blocks(text: str) -> list[str]:
    """Абзацы. Блок кода считается одним абзацем, даже если внутри есть пустые строки."""
    out, buf, fence = [], [], None
    for line in text.splitlines():
        m = FENCE.match(line)
        if m and fence is None:
            fence = m[1]
        elif m and line.strip().startswith(fence) and not line.strip().strip(fence[0]):
            fence = None
        if not line.strip() and fence is None:
            if buf:
                out.append("\n".join(buf))
            buf = []
        else:
            buf.append(line)
    if buf:
        out.append("\n".join(buf))
    return out


def split_page(text: str, limit: int = 1800) -> tuple[str, list[Chunk]]:
    """Заголовок страницы и её куски. Режем по разделам, длинные разделы - по абзацам."""
    parts = blocks("\n".join(line for line in text.splitlines() if not INCLUDE.match(line)))
    title = next((m[2] for b in parts if (m := HEADING.match(b.partition("\n")[0]))), "")
    trail, chunks, buf, anchor = [], [], [], ""

    def flush():
        body = "\n\n".join(buf).strip()
        if body:
            heading = " > ".join(name for _, name in trail) or title
            chunks.append(Chunk(heading, anchor, body))
        buf.clear()

    for block in parts:
        first, _, rest = block.partition("\n")
        m = HEADING.match(first)
        if m:
            flush()
            level, name, anchor = len(m[1]), m[2], m[3] or ""
            trail = [t for t in trail if t[0] < level] + [(level, name)]
            block = rest
        if not block.strip():
            continue
        if buf and sum(map(len, buf)) + len(block) > limit:
            flush()
        buf.append(block)
    flush()
    return title, chunks
