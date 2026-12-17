# compareDoc

Offline desktop tool to compare and merge files and folders.

Original product. Compare is read-only until you take merge pieces (left → right). Undo works step by step. Save to disk uses confirm + backup.

## Docs

- [File Compare Tool Architecture.md](File%20Compare%20Tool%20Architecture.md) — architecture
- [Build Plan.md](Build%20Plan.md) — locked decisions and build phases

## Status

**Phase 4** — friendlier desktop UI, piece merge (left → right), Undo/Redo, Save with backup, and HTML export.

## Setup

```bash
python -m venv .venv

# Windows
.venv\Scripts\activate

# macOS / Linux
# source .venv/bin/activate

pip install -r requirements.txt
```

## Layout

```
compare_tool/
  app/ui/       Desktop views (PySide6)
  app/cli.py    Command line entry
  core/         Models, rules, undo, backup
  engines/      Text and folder compare (no UI imports)
  sources/      Local files (SFTP later)
  reports/      HTML export
  tests/        Unit tests and fixtures
```

## Run tests

```bash
pytest
```

## Open the desktop app

```bash
python -m compare_tool.gui
```

Home → Compare files or Compare folders. On Text compare you can browse files or paste text.

- F5 compare, F7 previous difference, F8 next, Ctrl+O open
- Take → copies the current left difference into the right side
- Ctrl+Z undo, Ctrl+Y redo
- Save writes the right side after preview, confirm, and backup
- Export writes an HTML report

## Compare from the command line

```bash
python -m compare_tool path\to\left.txt path\to\right.txt
python -m compare_tool --left-text "alpha" --right-text "beta"
python -m compare_tool path\to\left_folder path\to\right_folder
python -m compare_tool path\to\left_folder path\to\right_folder --differences
python -m compare_tool path\to\left_folder path\to\right_folder --quick
```

Exit code `0` means both sides match, `1` means differences, `2` means a read error. `--quick` trusts size and modified time for folders.

## Licence

TBD before release. Check third-party library licences (PySide6, etc.) before shipping.
