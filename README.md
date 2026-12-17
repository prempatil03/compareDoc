# compareDoc

Offline desktop tool to compare and merge files and folders.

Original product. Compare is read-only until you take merge pieces (left → right). Undo works step by step. Save to disk uses confirm + backup.

## Docs

- [File Compare Tool Architecture.md](File%20Compare%20Tool%20Architecture.md) — architecture
- [Build Plan.md](Build%20Plan.md) — locked decisions and build phases

## Status

**Phase 1** — text compare engine, local reader, and command line. Folder compare and desktop UI come next.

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

## Compare from the command line

```bash
python -m compare_tool path\to\left.txt path\to\right.txt
python -m compare_tool --left-text "alpha" --right-text "beta"
```

Exit code `0` means the texts match, `1` means differences, `2` means a read error.

## Licence

TBD before release. Check third-party library licences (PySide6, etc.) before shipping.
