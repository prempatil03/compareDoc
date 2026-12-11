# File Compare Tool: Architecture

Prepared by Premanand Patil · 11 December 2026 · Draft for team review

## Goal

Build our own desktop tool to compare and merge files and folders. It must show exactly what changed, never alter a file without the user's action, and work fully offline. It is an original tool and does not reuse code or design from any commercial product.

## Scope

| Version | Included |
| --- | --- |
| 1 | Text compare, folder compare, HTML report |
| 2 | Merge, CSV and Excel compare, ignore rules |
| 3 | Image compare, folder sync, SFTP |

Three-way merge, cloud storage and AI features are out of scope for now.

## Technology

We propose **Python**: it is quick to build with and has mature libraries for each need.

| Need | Choice |
| --- | --- |
| Desktop UI | PySide6 (Qt) |
| Text diff | difflib (standard library) first, with our own Myers or Patience engine later if alignment is poor |
| File checks | pathlib, hashlib |
| Tables | csv, openpyxl |
| Images | Pillow |
| SFTP | Paramiko |
| Tests | pytest |
| Packaging | PyInstaller |

The team should check each library's licence before release.

## Layers

```
UI (PySide6)        Command line
          \            /
       Session and ignore rules
                 |
  Engines: text | folder | table | image
                 |
  Readers: encoding, CSV, Excel
                 |
  File sources: local, SFTP
```

Engines never import UI code. This lets us test them alone and reuse them from the command line.

## Folder structure

```
compare_tool/
  app/ui/         windows and views
  app/cli.py      command line entry
  core/models.py  shared result types
  core/rules.py   ignore rules
  engines/        text, folder, table, image
  sources/        local, sftp
  reports/        html export
  tests/
```

## Core design

Every engine takes two inputs and a set of rules, and returns the same kind of result.

```python
@dataclass
class Change:
    kind: str          # equal, added, removed, changed
    left: list[str]
    right: list[str]
    left_start: int
    right_start: int

class Engine(Protocol):
    def compare(self, left, right, rules) -> list[Change]: ...
```

Folder compare returns one entry per relative path with a status: same, different, left only, right only or error.

## How comparison works

**Text**

1. Read both files and detect the encoding.
2. Build a normalised copy of each line using the ignore rules, keeping the original for display.
3. Align the normalised lines.
4. For changed lines, compare characters to highlight the exact difference.

**Folder**

1. List both sides and match by relative path.
2. If sizes differ, mark as different.
3. If sizes match, compare contents by hash or byte by byte. A quick mode may trust size and modified time.

**Table:** match rows by a chosen key column, then compare cell by cell. Report duplicate keys.

## Safety and performance

- Comparison is read-only. Merge and sync show a preview and ask for confirmation.
- Back up a file before overwriting it.
- Run comparisons in a background thread, with progress and cancel.
- Read large files in chunks when hashing, and draw only visible rows.
- Never store passwords in code or plain text settings.

## Testing

Unit test each engine with small sample files, including empty files, different line endings, Unicode, binary files and permission errors. Use dummy data only.

## Milestones

| Step | Deliverable | Done when |
| --- | --- | --- |
| 1 | Text engine and command line | Changes are correct on all samples |
| 2 | Folder engine | Every status is reported correctly |
| 3 | Desktop UI | Two files or folders can be opened and compared |
| 4 | HTML report and installer | A teammate can install and run it |

## End-to-end user flow

```
Open app
   |
Choose: Text compare or Folder compare
   |
Pick left and right  -->  invalid path: show error, pick again
   |
Compare (progress bar, Cancel)
   |
Review: next / previous difference, filters
   |
   +-- Folder: double-click a file to open Text compare
   |
Export HTML report  or  (version 2) merge and save
```

## UI layout

**Home**

```
+------------------------------------------------+
| File   View   Help                             |
+------------------------------------------------+
|      [ Compare files ]   [ Compare folders ]   |
|  Recent comparisons                            |
+------------------------------------------------+
```

**Text compare**

```
+------------------------------------------------+
| [Compare] [Prev] [Next] [Rules] [Export]       |
| Left: path [Browse]    | Right: path [Browse]  |
|------------------------+-----------------------|
| 1  line                | 1  line               |
| 2  old value           | 2  new value          |
|------------------------------------------------|
| 3 differences  |  UTF-8  |  Ready              |
+------------------------------------------------+
```

**Folder compare**

```
+------------------------------------------------+
| [Compare] [Show: All / Differences] [Export]   |
| Left folder [Browse]   | Right folder [Browse] |
|------------------------------------------------|
| Name        | Status    | Left size | Right    |
| app.py      | Different | 4 KB      | 5 KB     |
| notes.txt   | Left only | 1 KB      |          |
+------------------------------------------------+
```

## Visual design

| Item | Rule |
| --- | --- |
| Added | Green background and a + marker |
| Removed | Red background and a - marker |
| Changed | Amber background and a \~ marker |
| Fonts | Monospace for file content, system font elsewhere |
| Themes | Light and dark |
| Shortcuts | F5 compare, F7 previous, F8 next, Ctrl+O open |

Markers go with colours so differences are clear without relying on colour.

## Build flow from start to release

1. Agree the version 1 scope and open questions.
2. Install Python and Git, then create the repository and a virtual environment.
3. Install packages: `pip install PySide6 pytest pyinstaller`.
4. Write the shared result types and sample test files.
5. Build and test the text engine, then the folder engine.
6. Add the command line, then the screens.
7. Add the HTML report, escaping file content so it cannot run as code.
8. Run tests on every push with GitHub Actions.
9. Package with PyInstaller on each target operating system.
10. Ask teammates to try it, fix issues and release.

## Also needed before release

- A README with setup steps and screenshots.
- A version number and change log.
- A log file for errors that does not record file contents.
- A licence decision and a check of library licences.

## Open questions for the team

- Which operating systems must version 1 support?
- What file sizes and folder sizes should it handle?
- Which comparison matters most to us: code, data or folders?
