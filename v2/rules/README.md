# Rulebook (v2)

The one rulebook of harnesswright, built anew. The older files stay as they are until we compare and decide what to
replace.

## Layout

One folder per layer, one file per area, one index per layer folder, and one `retired.md` per layer folder for
retired rules, split by area past 500 lines (HW-RULE-07).

| Folder | Layer | ID prefix |
|---|---|---|
| `core/` | 1 Principles | `CORE` |

Rule format, kinds, layers and precedence follow [03 · Standards](../../docs/design/03-standards.md), plus one part
the owner approved on 2026-11-03: **Review by**, the date by which the rule's owner checks the rule is still right.

## Areas added in v2

| Area | Covers | File |
|---|---|---|
| `SKILL` | What a good skill is | [core/skill.md](core/skill.md) |
| `CATALOG` | The whole set of skills a repository lists | [core/catalog.md](core/catalog.md) |
| `WORK` | Duties every role has on every task | [core/work.md](core/work.md) |
| `TEMPLATE` | Skill templates and the release skills built from them | [core/template.md](core/template.md) |
| `PLAN` | What makes a plan, a design and a story good, and how they are reviewed | [core/plan.md](core/plan.md) |
