# File Compare Tool — Build Plan

Prepared for team start · Based on Architecture (11 Dec 2026) · Decisions locked 11 Dec 2026

## 1. Product intent (what we are building)

A desktop tool where the user can **safely choose what to compare**, see **exactly what changed**, then **merge only the files currently in view** after preview and confirmation, with **Undo to revert**. Fully offline. Original product — no reuse of commercial compare-tool code or design.

**Runs on any OS in V1:** Windows, macOS, and Linux (Python + PySide6; package with PyInstaller per OS).

**User can start a compare in any of these ways:**

| Way | How the user provides content |
| --- | --- |
| File paths | Browse / open left and right files |
| Folder paths | Browse left and right folders |
| Paste text | Paste (or type) text into left and/or right panes — **in V1** |
| Mix | One side from file, other side from paste |
| From folder result | Double-click a differing file pair → open Text compare |

**Safety promise:** comparison never writes files. Applying merge pieces only changes the **in-view right side** until the user saves. Save to disk: preview + confirm + backup. **Undo** walks back user actions **one step at a time** (Office-style), including each merge piece.

**Scale:** no hard “max size” product limit. Design for **large files and large folders** (chunked hashing, background jobs, cancel, draw only visible rows, progress).

**Behaviour reference (ideas only):** tools like **Beyond Compare** — side-by-side diffs, take a difference from left into right piece-by-piece (line/hunk/row), Undo reverses those takes one by one. We take the *workflow idea* only. We do **not** copy Beyond Compare UI, branding, icons, layouts, or code. This remains an original product.

---

## 2. Locked decisions (from owner)

| Topic | Decision |
| --- | --- |
| OS | **Any** — Windows, macOS, Linux (not Windows-only) |
| Paste text | **Yes in V1** |
| File / folder size | **No fixed cap** — support large files and large folders |
| Merge | **In V1** — current text view only; **left → right** by piece |
| Undo | **In V1** — **Office-style stack**: undo each user step one by one (each take/merge piece, then save if needed) |
| Sync | Still **V3** — selected/shown folder rows only |
| Ignore rules / CSV / Excel | Still **V2** |
| Image / SFTP | Still **V3** |
| Commercial apps | Use as **behaviour idea** only (e.g. Beyond Compare); never copy UI/code |

---

## 3. Scope by version

### Version 1 — Compare + paste + merge + undo + report

- Text compare (files and/or pasted text)
- Folder compare (including large trees: progress, cancel, efficient listing/hash)
- Side-by-side view with markers (added / removed / changed)
- Copy selected text; paste into text buffers
- Navigate differences (prev / next)
- **Piece-by-piece merge (left → right)** in the current Text compare view
- **Undo stack** — reverse each take/edit **one step at a time** (like Word/Excel Undo)
- Save right side to disk only when user asks (confirm + backup); Undo can also reverse save via backup
- HTML report export
- Command line for text/folder compare
- Desktop UI (Home, Text, Folder)
- Progress + cancel; compare starts read-only until user takes a merge piece
- Cross-platform packaging (build on each target OS)

### Version 2 — Rules + tables

- Ignore rules (whitespace, case, patterns)
- CSV / Excel compare

### Version 3 — Sync + media + remote

- Folder sync of items currently shown / selected in the Folder view only
- Image compare
- SFTP as a file source

**Still out of scope:** three-way merge, cloud storage, AI.

---

## 4. Planning model (how the product is structured)

```
┌─────────────────────────────────────────────────────────┐
│  INPUT LAYER (user chooses source safely)               │
│  • Pick file   • Pick folder   • Paste / type text      │
│  • Validate path exists + readable before compare       │
└───────────────────────────┬─────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────┐
│  SESSION LAYER                                          │
│  • Left/right source type (file | folder | buffer)      │
│  • Ignore rules (stub in V1, real in V2)                │
│  • Job state: idle | running | cancelled | done | error │
│  • Undo stack: every user step (take piece, edit, save) │
└───────────────────────────┬─────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────┐
│  ENGINES (no UI imports)                                │
│  • Text engine   • Folder engine                        │
│  • Table / Image later                                  │
│  Return shared Change / FolderEntry results             │
└───────────────────────────┬─────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────┐
│  VIEW LAYER                                             │
│  • Left = source of truth for takes; Right = editable   │
│  • Hit/select a diff on left → apply that piece to right│
│  • Also support row/hunk based take (not whole file)    │
│  • Undo / Redo (optional) one step at a time            │
└───────────────────────────┬─────────────────────────────┘
                            │
┌───────────────────────────▼─────────────────────────────┐
│  WRITE ACTIONS (V1 save; V3 sync) — view/selection only │
│  • In-view takes do not touch disk until Save           │
│  • Save → preview → confirm → backup → write right file │
│  • Undo pops stack: undo take in view, or undo save     │
│  • Sync (V3): selected folder rows → preview → apply    │
└─────────────────────────────────────────────────────────┘
```

**Rule:** Engines never import UI. CLI and desktop both call the same engines.

---

## 5. Core data model (shared types — plan, not code yet)

| Type | Purpose |
| --- | --- |
| `Source` | Left or right: `kind` = file / folder / text_buffer; path or buffer id |
| `Rules` | Ignore options (empty/stub in V1) |
| `Change` | One text hunk: kind (equal/added/removed/changed), left/right lines, start indexes |
| `FolderEntry` | Relative path + status (same/different/left_only/right_only/error) + sizes |
| `CompareJob` | Session id, sources, progress %, cancel flag, result or error |
| `MergePiece` | One difference unit (hunk / line range / row) the user can take left→right |
| `UndoEntry` | One reversible step: `take_left_to_right` \| `edit_right` \| `save_file` + enough data to reverse it |
| `UndoStack` | Ordered list of `UndoEntry` — pop one = Undo once (Office-style) |
| `WriteAction` | On save: path written + backup path (so Undo of save can restore disk) |
| `SyncPlan` | Selected folder rows + direction (**V3**) |

Every engine: `compare(left, right, rules) → list[Change]` or folder entries.

---

## 6. User flows (end to end)

### A. Text compare from files + piece merge (Beyond Compare–style idea)

1. Home → Compare files  
2. Browse left file, browse right file (or type path)  
3. Invalid/unreadable → clear error, pick again  
4. Compare → progress + Cancel (works for large files)  
5. Review diffs; Prev/Next; filter; **copy** text from either side  
6. **Merge piece:** user selects / hits a difference (shown with left as the source piece) → that piece is applied **into the right pane** (not whole file at once)  
7. Repeat for other hunks/rows as needed — each take pushes one entry on the **Undo stack**  
8. **Undo** removes the last take (right pane goes back one step), again and again like Word/Excel  
9. When happy: **Save** right side to disk → preview → confirm → backup → write (also one Undo step that restores from backup)  

### B. Text compare from paste (V1)

1. Open Text compare  
2. Paste/type into left and/or right (no file required)  
3. Optional: “Load from file” into one side only  
4. Same compare / piece-take / Undo stack flow  
5. Save right (or choose path) when user asks → confirm + backup  
6. Undo still walks back takes, then save, one step at a time  

### C. Folder compare → drill into file

1. Home → Compare folders  
2. Pick left/right folders (large folders OK — progress + cancel)  
3. Compare → table of Name / Status / sizes  
4. Filter All / Differences  
5. Double-click a file pair → Text compare → piece merge + Undo as above  
6. Export HTML  
7. (V3) Select rows → Sync preview → Confirm → apply with backup; each sync op is also undoable step-by-step  

### D. Merge + Undo model (locked)

**Merge direction (V1 default):** **Left → Right**.  
User looks at a difference on the left, acts on that piece, and the matching content is merged into the right view.

**Piece / row based (not whole-file only):**

| Unit | Meaning |
| --- | --- |
| Hunk / block | One aligned difference region (added / removed / changed lines) |
| Row / line range | Finer take when user selects specific lines |
| Whole remaining | Optional later: “copy all left diffs to right” — still records as many undoable steps or one bulk step that Undo can reverse |

**Undo (like Office Word/Excel):**

1. Every user action that changes the right pane (or disk) = **one stack entry**  
2. Undo = pop **one** entry and reverse it  
3. User can keep pressing Undo to go back step by step through all takes  
4. In-view takes do **not** write disk; only **Save** writes disk (with backup)  
5. Undoing a Save restores the file from backup  

This is **not** “one Undo that only undoes the whole save.” It is **piece-by-piece undo** of the merge work the user did.

---

## 7. UI screens

| Screen | Job |
| --- | --- |
| Home | Compare files / Compare folders / Recent |
| Text compare | Paths **or paste**, dual panes, take left→right per piece, Undo stack |
| Folder compare | Folder paths, status table, open text compare |
| Save confirm | Preview before writing the **right** side to disk (**V1**) |
| Sync preview | What will be copied for selected rows (**V3**) |

**Toolbar (Text):** Compare | Prev | Next | **Take →** (left piece into right) | **Undo** | Save | Export  

**Visual rules:** green + / red − / amber ~ ; monospace for content; light & dark; F5 compare, F7 prev, F8 next, Ctrl+O open, **Ctrl+Z Undo** (one step), optional Ctrl+Y Redo. Markers + colour for accessibility.

**Copy/paste:** select + copy from either pane; paste into text-buffer sides anytime.

**Merge UX (idea from Beyond Compare–class tools, original UI):** left shows the source difference; user hits Take on the current diff (or selected lines/rows); right pane updates for that piece only; Undo peels those takes back one by one.

---

## 8. Large file / large folder design (V1 requirement)

| Concern | Approach |
| --- | --- |
| Huge text files | Stream/read with progress; align in background thread; virtualized line view (only visible rows) |
| Huge folders | Walk with progress; cancel; hash in chunks; optional quick mode (size + mtime) then full hash |
| Memory | Do not load entire multi‑GB binary into UI as text; detect binary and report “binary / different” without full text view |
| UI | Never freeze — QThread/worker + progress bar + Cancel |

No artificial product “max MB” message unless the OS itself runs out of memory/disk; then show a clear error.

---

## 9. Folder layout (target project)

```
compare_tool/
  app/ui/         Home, TextCompare, FolderCompare, MergePreview
  app/cli.py      Command line entry
  core/models.py  Source, Change, FolderEntry, MergePiece, UndoEntry, UndoStack
  core/rules.py   Ignore rules (stub → full in V2)
  core/undo.py    Office-style undo stack (take / edit / save)
  core/backup.py  Backup before disk save; restore on undo-save
  engines/        text.py, folder.py  (+ table, image later)
  sources/        local.py  (+ sftp later)
  reports/        html.py
  tests/          sample files + unit tests (incl. large-ish fixtures)
```

---

## 10. Step-by-step build sequence (start here)

Do **one step at a time**. Compare engines first; then UI; then merge + undo before calling V1 done.

### Phase 0 — Agree and set up

| Step | Deliverable | Done when |
| --- | --- | --- |
| 0.1 | Decisions locked (this doc section 2) | Done |
| 0.2 | Git repo + Python venv | `python -m venv` works |
| 0.3 | Install: PySide6, pytest, PyInstaller | Imports succeed on each OS we build |
| 0.4 | Create empty package folders as above | Layout exists |
| 0.5 | Sample test files (empty, UTF-8, CRLF/LF, binary, permission, larger samples) | Fixtures ready |

### Phase 1 — Shared model + Text engine + CLI

| Step | Deliverable | Done when |
| --- | --- | --- |
| 1.1 | `Change`, `Source`, `Rules` stub, `WriteAction` | Types used by tests |
| 1.2 | Encoding detect + read text (file or buffer) | Unicode samples pass |
| 1.3 | Text align with difflib; char highlight on changed lines | Diffs match samples |
| 1.4 | CLI: compare two files or paste/buffer inputs | Correct output on samples |
| 1.5 | pytest for empty, line endings, Unicode, binary/error | All green |

### Phase 2 — Folder engine (large-folder ready)

| Step | Deliverable | Done when |
| --- | --- | --- |
| 2.1 | List + match by relative path | Left/right only correct |
| 2.2 | Size then chunked hash; optional quick mode | Statuses correct |
| 2.3 | Progress + cancel hooks | Large tree can be aborted |
| 2.4 | CLI folder compare + pytest | Nested / empty / unreadable pass |

### Phase 3 — Desktop UI (compare + paste)

| Step | Deliverable | Done when |
| --- | --- | --- |
| 3.1 | Home screen | Two entry buttons work |
| 3.2 | Text screen: browse files **and** paste buffers | Both input ways work |
| 3.3 | Dual pane + markers + prev/next + copy | Review usable |
| 3.4 | Background thread, progress, cancel | UI stays responsive on large inputs |
| 3.5 | Folder screen + double-click → text | Drill-down works |
| 3.6 | Light/dark + shortcuts | Matches visual rules |

### Phase 4 — Piece merge + Office-style Undo + HTML + package (**end of V1**)

| Step | Deliverable | Done when |
| --- | --- | --- |
| 4.1 | Take current diff **left → right** (hunk / selected lines) | Right pane updates for that piece only |
| 4.2 | **Undo stack**: each take (and edit) is one reverse step | Ctrl+Z / Undo goes back one by one like Office |
| 4.3 | Save right to disk: preview + confirm + backup | No silent overwrite |
| 4.4 | Undo of Save restores file from backup | Disk revert works |
| 4.5 | HTML export with escaped content | Opens safely in browser |
| 4.6 | Error log (no file contents) | Failures diagnosable |
| 4.7 | README, version, changelog | Teammate can install from docs |
| 4.8 | PyInstaller on Windows + macOS + Linux as available | Runs without Python |
| 4.9 | Licence check of libraries | Cleared for release |

### Phase 5 — V2 (rules + tables)

| Step | Deliverable | Done when |
| --- | --- | --- |
| 5.1 | Ignore rules wired into text engine | Rules change results |
| 5.2 | CSV/Excel engine | Keyed row compare works |

### Phase 6 — V3 (sync + image + SFTP)

| Step | Deliverable | Done when |
| --- | --- | --- |
| 6.1 | Select rows → Sync plan + preview + backup + undo | Only selected/shown items |
| 6.2 | Image compare / SFTP | Per architecture |

---

## 11. Safety and performance checklist (every phase)

- [ ] Compare starts read-only until user takes a piece  
- [ ] Takes are **left → right**, piece/hunk/row based — not whole file only  
- [ ] **Undo stack** reverses each take one by one (Office-style)  
- [ ] Disk write only on Save: preview → confirm → backup  
- [ ] Undo of Save restores from backup  
- [ ] Merge only for **current text view**; sync later only for **selection**  
- [ ] Large files/folders: chunked work, virtualized UI, cancel  
- [ ] Binary files not forced into full text merge UI  
- [ ] No copy of commercial UI/code (Beyond Compare = idea reference only)  
- [ ] Passwords never in code or plain settings (V3 SFTP)  
- [ ] Logs never store file contents  
- [ ] Builds tested on more than one OS when possible  

---

## 12. Remaining open questions

1. **App licence?** (and confirm PySide6 / other library licences before release)  
2. **Also allow Take right → left?** V1 default is left → right only; both directions later if you want  
3. **Primary use first to harden?** Code, documents, or folders? (optional priority only; all are in V1)  

---

## 13. Recommended start order

1. Phase 0 setup (venv + folders + samples).  
2. Phase 1 text engine + tests + CLI.  
3. Phase 2 folder engine (large-folder ready).  
4. Phase 3 UI with paste.  
5. Phase 4 **piece take left→right** + **Office-style Undo stack** + Save + HTML + cross-OS package → **V1 complete**.

**Do not start merge UI until Phase 1 tests pass. Do not call V1 done until Undo walks back merge pieces one by one.**

---

## 14. Explicit non-goals until later

- Changing connection strings, class connections, or any secret config (ask owner first)  
- Copying Beyond Compare (or any commercial) UI, layout, icons, or code — **ideas only**  
- Three-way merge, cloud, AI  
- Silent sync of entire drives without preview  
- Hard file-size rejection limits as a product feature  

---

*Decisions above are locked. Phase 0 can begin when you say to start. No feature coding until then.*
