# Skills

Agent Skills served in the shape defined by SEP-2640, the MCP Skills extension
(`io.modelcontextprotocol/skills`), which delegates the skill format to the Agent Skills
specification.

Each skill is a directory whose name equals the `name` field of its `SKILL.md` frontmatter:

```
skills/<name>/SKILL.md            required, YAML frontmatter with name and description, then prose
skills/<name>/references/*.md     optional supporting files, resolved relative to the skill root
```

Under SEP-2640 a skill is exposed through the existing Resources primitive, so
`skills/windows-desktop-control` maps to:

- `skill://windows-desktop-control/SKILL.md` - the instructions
- `skill://windows-desktop-control/references/tool-map.md` - a supporting file

Progressive disclosure is the point: a host may read the frontmatter of `SKILL.md` to decide
whether the skill is relevant, and only then read the body and the supporting files. Servers
that declare the extension must implement `skills/list` and `skills/get` and serve the bytes
through `resources/read`; this server does not implement those methods yet, so the directory
currently ships as content that a host or wrapper can read and serve. Nothing here depends on
that wiring: the files are plain Markdown with frontmatter.
