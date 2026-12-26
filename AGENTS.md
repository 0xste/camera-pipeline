# Agent notes

This file is for an AI coding agent (or a human skimming fast) picking up this repo. The behavior
contract lives in [SPEC.md](SPEC.md) — read that first if you're changing anything, not just this file.

## What this is

A single Python script, `photo`, that imports photos from a camera card, keeps them sorted and
deduplicated by content hash, and checks they're backed up. It runs directly against someone's real
photo library. There is no staging environment — the "production system" is a person's irreplaceable
photos.

## Before changing anything

1. Read [SPEC.md](SPEC.md). If your change would make the script's behavior disagree with it, update
   both in the same commit — they're meant to never drift.
2. **Never run a command that moves or renames files against real data while developing.** Point
   `PHOTO_CONFIG` at a scratch config with a throwaway `library`/`state`/`exports` under `/tmp`, seed
   it with a handful of dummy files, and verify there first.
   ```
   PHOTO_CONFIG=/tmp/photo-test/config.json ./photo import --dry-run
   ```
3. Read-only commands (`check`, `audit` without `--fix`, `find-duplicates`, `find`, `cleanup`,
   `remove-duplicates plan`) are always safe to run against a real library — they never write. Use
   them freely to sanity-check a change's output against the current (unmodified) behavior before
   and after your edit, by diffing the printed report.
4. Every mutating path has a dry-run or a plan-then-apply split for a reason: preserve that shape.
   Don't add a new mutation that skips straight to moving files without a plan a person (or this
   doc's reviewer) can read first.

## Layout

It's one file (`photo`) on purpose — this is a personal tool, not a framework, and the file is small
enough to read end to end. Functions are grouped roughly in the order they're first needed:
constants → `say`/`Index`/`fingerprint` primitives → naming → `import` → `check` → duplicates/plans →
`audit` → `cleanup` → `argparse` wiring in `main()`. Don't introduce a package split, a config
framework, or a plugin system for a tool this size — if a change needs that much structure, that's a
sign the change is too big, not that the tool needs restructuring first.

## Conventions already in the code — keep following them

- `say(text)` both prints and appends to `REPORT`, so every command's full output is captured for
  `save_report()`. Never call `print()` directly in a command; use `say()`.
- `Stop(message)` is the one exception type for problems a person should see as a one-line message,
  not a traceback. Raise it for anything expected (missing config, no card, bad plan number); let
  everything else propagate to `main()`'s generic `except (OSError, sqlite3.Error)`.
- Comments explain *why*, not *what* — e.g. why `os.link` is used instead of `shutil.move`, why a
  partial copy is re-read with `nocache=True`. Don't add comments that restate the line below them.
- No new redundancy: if the same small computation (like `name_candidates()`) is needed in more than
  one place, factor it once rather than inlining it again.

## Dependencies

- Python 3.9+, standard library only — no third-party packages, no `requirements.txt` needed.
- `exiftool` on `$PATH` (`brew install exiftool` on macOS) or pointed to explicitly via the
  `exiftool` key in `config.json`.
- macOS-specific bits: `os.stat().st_flags` / `os.chflags` for the Finder lock flag, and the
  `F_NOCACHE` fcntl for verified re-reads. This won't run as-is on Linux/Windows without adapting
  those two spots.

## Testing

```
python3 -m unittest discover
```

`tests/` uses only the standard library (`unittest`) — no `pip install` needed — and every test runs
against a scratch library/exports/state under a temp directory (`tests/helpers.PhotoTestCase`),
never the real one. It covers naming (`new_name`, `camera_name`, `name_candidates`,
`changed_since_import`), the fingerprint cache (`Index`), the `remove-duplicates` plan → apply → undo
round trip, `audit` on an unsorted/duplicate library, and `import`'s duplicate detection — all without
needing ExifTool, since none of those paths call it with a non-empty file list. The handful of tests
that copy a genuinely new file (`tests/test_import.py::ImportCopiesNewFilesTests`) do need ExifTool on
`$PATH` and skip themselves if it isn't there.

Run this before and after any change, not just the manual read-only-diff check in step 3 above. If
you add a command or change naming/plan behavior, add a test for it in the same commit — that's what
keeps this file's claims about "core behavior unchanged" actually checkable instead of asserted.
