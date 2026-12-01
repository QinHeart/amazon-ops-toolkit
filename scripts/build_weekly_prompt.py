"""从 Skill 入口和引用资料生成一份可随对话发送的周报提示词。"""

import re
import tempfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills" / "amazon-ops-weekly-review"
OUTPUT = ROOT / "prompts" / "运营周报提示词.md"
REFERENCE = re.compile(r"\[([^\]]+)\]\(references/([a-z0-9-]+)\.md\)")


def embed_reference(path):
    """将独立资料的标题降低一级，原样保留围栏内的请求示例。"""
    lines = []
    fence = ""
    for line in path.read_text(encoding="utf-8").splitlines():
        if fence:
            stripped = line.strip()
            if stripped.startswith(fence) and not stripped.strip(fence[0]):
                fence = ""
        elif match := re.match(r"^\s*(`{3,}|~{3,})", line):
            fence = match.group(1)
        elif re.match(r"^#{1,5} ", line):
            line = "#" + line
        lines.append(line)
    return "\n".join(lines).strip()


def build():
    source = (SKILL / "SKILL.md").read_text(encoding="utf-8")
    _, metadata_end, body = source.partition("\n---\n")
    if not source.startswith("---\n") or not metadata_end:
        raise ValueError("SKILL.md 缺少完整的文件头")
    title, example_and_workflow = body.strip().split("\n", 1)
    if not title.startswith("# "):
        raise ValueError("SKILL.md 缺少文档标题")

    refs = list(dict.fromkeys(name for _, name in REFERENCE.findall(body)))
    available = {p.stem for p in (SKILL / "references").glob("*.md")}
    if set(refs) != available:
        raise ValueError(f"入口引用和资料目录不一致：{set(refs) ^ available}")

    workflow = REFERENCE.sub(r"[\1](#ref-\2)", example_and_workflow).strip()
    instructions = (
        "打开已连接领星 MCP 和 SparkX MCP 的 AI 对话，把这份 Markdown 整份发进去，"
        "或复制全文。把下面例句里的站点和姓名换成自己的即可。"
        "在同一对话里，下周可以直接说“按同一站点和负责人，更新上一个完整周”。"
    )
    sections = [title + "提示词", instructions, workflow]
    for name in refs:
        content = embed_reference(SKILL / "references" / (name + ".md"))
        sections.append(f'<a id="ref-{name}"></a>\n\n{content}')
    output = "\n\n".join(sections) + "\n"
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUTPUT.parent) as temp_dir:
        draft = Path(temp_dir) / OUTPUT.name
        draft.write_text(output, encoding="utf-8")
        draft.replace(OUTPUT)


if __name__ == "__main__":
    build()
