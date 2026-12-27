# todotool (POC)

Small Typer CLI for tracking todo + 1on1 items.

## Quickstart

```bash
python -m pip install -e .
item add "Draft roadmap"
item add --type 1on1 --report alex "Discuss promotion packet"
item list
item complete 1
item relay 2 --outcome "Owner assigned"
item follow-up 2 "Send the project brief"
item edit 1 --text "Draft revised roadmap" --due 2026-05-10
item list --due overdue
item search roadmap --type todo
item reopen 1
item list --closed
item archive 1
item list --archived
item search roadmap --closed --archived
item unarchive 1
```

## Behavior

- `list`/`search` default to open + non-archived items.
- `--closed` includes `completed` + `relayed`.
- `--archived` includes archived items.
- `complete` only works for `todo`.
- `relay` only works for `1on1`.
- `follow-up` adds a todo linked to an already-relayed `1on1` item.
- `add --type 1on1` requires `--report`.
- Due dates use `YYYY-MM-DD`; `list` and `search` accept `--due today` or `--due overdue`.
- `edit` can update text, a 1on1 report, or a due date; use `--clear-due` to remove a due date.
- `reopen` restores a completed or relayed item to open; `unarchive` restores an archived item.

Data is stored at `~/.todotool/items.db`.

## Notes
This repo is a test of using VS Code agent mode. I wanted to see what the experience was like. I had generally minimal correction on that agents as they ran; hopefully nothing embarssing is being checked in that I missed during review. I produced only IMPLEMENTATION_PLAN.md. This first checkin is 100% agent produced.