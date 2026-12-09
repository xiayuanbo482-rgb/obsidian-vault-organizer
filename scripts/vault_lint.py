#!/usr/bin/env python3
"""
Obsidian Vault Health Check (vault_lint.py)
Zero-dependency linter for obsidian-vault-organizer skill.

Checks:
1. Vault overview (markdown & attachment counts by top-level directory)
2. High-frequency unresolved [[wikilinks]] (candidates for 03 知识卡/)
3. YAML frontmatter & tag conventions
4. Attachment integrity (orphan attachments & broken embeds)
"""

import os
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

IGNORED_DIRS = {
    ".obsidian",
    ".git",
    ".trash",
    ".claudian",
    ".codex-obsidian",
    ".workbuddy",
    "templates",
    "Excalidraw",
}

WIKILINK_RE = re.compile(r"(!?)\[\[([^\[\]]+)\]\]")
CODE_FENCE_RE = re.compile(r"```.*?```", re.DOTALL)
INLINE_CODE_RE = re.compile(r"`[^`\n]+`")


def strip_code(text: str) -> str:
    text = CODE_FENCE_RE.sub("", text)
    text = INLINE_CODE_RE.sub("", text)
    return text


def parse_frontmatter(text: str):
    if not text.startswith("---\n") and not text.startswith("---\r\n"):
        return None, text
    lines = text.splitlines()
    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        return None, text
    fm_lines = lines[1:end_idx]
    body = "\n".join(lines[end_idx + 1 :])
    return fm_lines, body


def extract_fm_fields(fm_lines):
    fields = {}
    tags = []
    in_tags = False
    issues = []

    for line in fm_lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if in_tags:
            if stripped.startswith("- "):
                val = stripped[2:].strip().strip("'\"")
                tags.append(val)
                if val.startswith("#"):
                    issues.append(f"YAML tag 不应带 `#` 前缀：{val}")
                continue
            elif not line.startswith(" ") and not line.startswith("\t"):
                in_tags = False

        if ":" in line and not line.startswith(" ") and not line.startswith("\t"):
            key, _, val = line.partition(":")
            key = key.strip()
            val = val.strip()
            fields[key] = val
            if key == "tags":
                if val.startswith("[") and val.endswith("]"):
                    inner = val[1:-1].strip()
                    if inner:
                        for item in inner.split(","):
                            t = item.strip().strip("'\"")
                            if t:
                                tags.append(t)
                                if t.startswith("#"):
                                    issues.append(f"YAML tag 不应带 `#` 前缀：{t}")
                elif not val:
                    in_tags = True
    return fields, tags, issues


def collect_vault_files(vault: Path):
    md_files = []
    attachment_files = []

    for root, dirs, files in os.walk(vault):
        rel_root = Path(root).relative_to(vault)
        dirs[:] = [d for d in dirs if d not in IGNORED_DIRS and not d.startswith(".")]
        for fname in files:
            if fname.startswith("."):
                continue
            fpath = Path(root) / fname
            rel_path = fpath.relative_to(vault)
            if fname.endswith(".excalidraw.md"):
                continue
            if fname.endswith(".md"):
                md_files.append(rel_path)
            elif rel_root.parts and rel_root.parts[0] == "attachment":
                attachment_files.append(rel_path)
    return sorted(md_files), sorted(attachment_files)


def main():
    vault_arg = sys.argv[1] if len(sys.argv) > 1 else "."
    vault = Path(vault_arg).expanduser().resolve()
    if not vault.is_dir():
        print(f"Error: Vault directory not found: {vault}", file=sys.stderr)
        sys.exit(1)

    md_files, attachment_files = collect_vault_files(vault)

    # Index existing note targets (stem and relative path without .md)
    existing_note_stems = {p.stem for p in md_files}
    existing_note_rel = {p.with_suffix("").as_posix() for p in md_files}
    existing_attachments_rel = {p.as_posix() for p in attachment_files}
    existing_attachments_name = {p.name for p in attachment_files}

    dir_counts = Counter()
    for p in md_files:
        top = p.parts[0] if len(p.parts) > 1 else "(根目录)"
        dir_counts[top] += 1

    unresolved_links = Counter()
    unresolved_sources = defaultdict(set)
    referenced_attachments = set()
    broken_embeds = []
    fm_issues = []

    for rel_path in md_files:
        full_path = vault / rel_path
        try:
            content = full_path.read_text(encoding="utf-8")
        except Exception as exc:
            fm_issues.append((rel_path.as_posix(), f"无法读取文件：{exc}"))
            continue

        fm_lines, body = parse_frontmatter(content)
        if fm_lines is None:
            fm_issues.append((rel_path.as_posix(), "缺少 YAML Frontmatter"))
        else:
            fields, tags, issues = extract_fm_fields(fm_lines)
            if "type" not in fields or not fields["type"]:
                issues.append("缺少 `type` 字段")
            if not tags:
                issues.append("缺少 `tags`")
            for issue in issues:
                fm_issues.append((rel_path.as_posix(), issue))

        cleaned = strip_code(body)
        for is_embed, raw_target in WIKILINK_RE.findall(cleaned):
            # Remove alias and heading/block anchor
            target = raw_target.split("|", 1)[0].split("#", 1)[0].strip()
            if not target:
                continue

            if is_embed == "!":
                # Could be an attachment or embedded note
                if target in existing_attachments_rel or target in existing_attachments_name:
                    referenced_attachments.add(target)
                elif target in existing_note_stems or target in existing_note_rel:
                    pass
                else:
                    # Check suffix match against attachment paths
                    matched = [
                        a for a in existing_attachments_rel if a.endswith(target)
                    ]
                    if matched:
                        referenced_attachments.update(matched)
                    else:
                        broken_embeds.append((rel_path.as_posix(), target))
            else:
                # Normal wikilink
                if (
                    target not in existing_note_stems
                    and target not in existing_note_rel
                    and target not in existing_attachments_rel
                ):
                    unresolved_links[target] += 1
                    unresolved_sources[target].add(rel_path.as_posix())

    # Identify orphan attachments
    orphan_attachments = []
    for att in attachment_files:
        rel_str = att.as_posix()
        if rel_str not in referenced_attachments and att.name not in referenced_attachments:
            orphan_attachments.append(rel_str)

    # Print structured Markdown report
    print(f"# Obsidian 知识库体检报告\n")
    print(f"- **Vault 路径**：`{vault}`")
    print(f"- **Markdown 笔记总数**：{len(md_files)}")
    print(f"- **附件总数（`attachment/`）**：{len(attachment_files)}\n")

    print("## 1. 目录分布")
    for folder, count in sorted(dir_counts.items()):
        print(f"- `{folder}`：{count} 篇")
    print()

    print("## 2. 高频空 `[[双链]]` 排行（升级为 `03 知识卡/` 候选）")
    if not unresolved_links:
        print("- 当前没有未建页的 `[[双链]]`。")
    else:
        multi = [(k, v) for k, v in unresolved_links.most_common() if v >= 2]
        if multi:
            print(f"- 共发现 {len(unresolved_links)} 个空双链，其中出现 >= 2 次的有 {len(multi)} 个：")
            for link, count in multi[:20]:
                src_count = len(unresolved_sources[link])
                print(f"  - `[[{link}]]`：出现 {count} 次（分布于 {src_count} 篇笔记）")
        else:
            print(f"- 共发现 {len(unresolved_links)} 个空双链，目前均仅出现 1 次（暂无需升级建卡）。")
    print()

    print("## 3. YAML Frontmatter 与标签检查")
    if not fm_issues:
        print("- 全部笔记 Frontmatter 规范，无异常。")
    else:
        for path, msg in fm_issues:
            print(f"- `{path}`：{msg}")
    print()

    print("## 4. 附件与嵌入链接检查")
    if not orphan_attachments and not broken_embeds:
        print("- 无孤立附件，无失效嵌入链接。")
    else:
        if orphan_attachments:
            print(f"- **孤立附件（{len(orphan_attachments)} 个）**：")
            for att in orphan_attachments:
                print(f"  - `{att}`")
        if broken_embeds:
            print(f"- **失效嵌入（{len(broken_embeds)} 处）**：")
            for src, target in broken_embeds:
                print(f"  - `{src}` → `![[{target}]]`")


if __name__ == "__main__":
    main()
