# obsidian-vault-organizer

An Agent Skill for organizing and incrementally syncing local materials (Word, PDF, Markdown, images) into an **Obsidian** personal knowledge base, with a built-in zero-dependency vault health linter.

Designed for humanities & social-science students, researchers, and lifelong learners who keep taking raw notes in their favorite tools (e.g., an ongoing semester Word document) and let AI agents periodically organize and maintain Obsidian as a clean, interlinked knowledge layer.

---

## Core Design Principles

1. **Incremental Protection First**: Never rebuild existing notes from scratch. Read existing notes first, append/integrate only new content, and strictly protect user-written reflections, highlights (`==...==`), and manual annotations.
2. **Full Image Reading, Selective Saving**: Every embedded image in local documents is extracted and read so no information is skipped. Text-heavy slides and document photos are transcribed into structured Markdown (`> **课件｜...**` callouts); only pure visual assets (maps, charts, historical photos, diagrams, handwritten boards) are saved to `attachment/`.
3. **Auto Web-Search Completion for Sparse Notes**: When source notes contain only keywords, names, treaties, or brief outlines, the agent automatically verifies authoritative context via web search and weaves it seamlessly into coherent prose (briefly noted in the header info block).
4. **Dual-Track Writing Style**:
   - **Academic** (courses, literature reviews, academic concept cards): coherent, restrained scholarly prose without noisy symbols or fragmented bullet lists.
   - **General / Life / Work**: flexible, practical, and free-form layouts tailored to the material.
5. **Restrained Wikilinks & Lazy Card Creation**: Prioritize linking existing vault notes; avoid flooding the vault with empty placeholder pages. Promote high-frequency unresolved `[[links]]` to `03 知识卡/` only when warranted.
6. **Zero Placeholder Clutter**: No `待补` / TODO blocks scattered across notes.

---

## Structure

```text
obsidian-vault-organizer/
├── SKILL.md                          # Core routing, guardrails, and OFM conventions
├── references/
│   ├── course-note-spec.md           # Ongoing course homepage + incremental lecture notes
│   ├── literature-note-spec.md       # 6-section academic literature reading notes
│   └── general-note-spec.md          # Cross-domain concept cards, general reading, projects
└── scripts/
    └── vault_lint.py                 # Zero-dependency Python vault health check
```

---

## Installation

Clone or copy this repository into your global agent skills directory (compatible with Antigravity, Claude Code, Codex, Cursor, and other tools following the Agent Skills standard):

```bash
git clone https://github.com/xiayuanbo482-rgb/obsidian-vault-organizer.git ~/.agents/skills/obsidian-vault-organizer
```

---

## Vault Health Check (`vault_lint.py`)

Run the zero-dependency Python 3 linter anytime against your Obsidian vault:

```bash
python3 ~/.agents/skills/obsidian-vault-organizer/scripts/vault_lint.py "/path/to/your/vault"
```

It reports:
- Markdown note and attachment counts by top-level directory
- High-frequency unresolved `[[wikilinks]]` (candidates to promote into `03 知识卡/`)
- YAML frontmatter and tag convention checks
- Orphan attachments and broken `![[embed]]` links

---

## License

MIT
