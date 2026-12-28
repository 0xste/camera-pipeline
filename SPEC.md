# Spec

The exact rules `photo` follows. If the script and this file disagree, that's a bug — in one of them.

## File kinds

| Set | Extensions |
|---|---|
| `RAW` | `.raf` |
| `VIDEO` | `.mov`, `.mp4` |
| `IMPORT` (`RAW \| VIDEO`) | what `import` copies from a card by default |
| `MEDIA` | `IMPORT` plus `.jpg`, `.jpeg`, `.heic`, `.hif`, `.tif`, `.tiff`, `.png`, `.dng` |

Matching is by extension only, case-insensitively. Dotfiles are never touched.

## Identity

A file's identity is the SHA-256 of its bytes (`fingerprint()`). MD5 is also kept, because that's
what Amazon Photos' own database uses for `check`. Two files are "the same photo" if their SHA-256
matches, regardless of name, folder, or timestamps.

Fingerprints are cached in `state/fingerprints.db` (SQLite), keyed by path, and only re-read when a
file's size or mtime no longer matches what's cached. A `seen` table separately remembers every
SHA-256 ever imported into the library, by name, even after the file is later removed — that's how
`import` knows to skip re-copying something you deleted on purpose, and how `audit` reports files
that vanished.

## Naming

A sorted file's folder and name are derived from its capture time, camera-given name, and fingerprint:

```
YYYY/MM/YYYY-MM-DD_HHMMSS_<camera-name>_<code><ext>      — DateTimeOriginal known
undated/undated_<camera-name>_<code><ext>                — DateTimeOriginal missing or "0000:…"
```

- `<camera-name>` is the stem of the file's original name, lowercased (e.g. `dscf1001`), with
  Lightroom's `-2`, `-3`, … duplicate-name suffix stripped back off.
- `<code>` is the first 8 hex characters of the SHA-256. If that collides with a different photo
  already at that path, the first 16 characters are used instead (`name_candidates()` tries both,
  in that order).
- A sidecar (`.xmp`) takes its photo's new name with `.xmp` appended to the extension
  (`…_DSCF1001_a1b2c3d4.RAF.xmp`), so it sorts next to the raw it edits.

A path matches this scheme exactly when `audit` considers it correctly placed. `SORTED` (the regex
`(?:\d{4}/\d\d|undated)(?:/|$)`) decides whether a folder counts as "already sorted" at all.

## Commands

All of these open `state/lock` with a non-blocking exclusive flock; only one `photo` command runs
at a time against a given `state/` directory. `setup` is the exception: it only writes the config.

### `setup`
- Also runs first, before any other command, when there is no config file. The command then carries
  on if the config was saved, and stops (exit `2`) if not, including when there is no input to read.
- Asks for `exiftool`, `library`, `exports`, `state` and `amazon`, suggesting the current config's
  value, else what it detects or the defaults in `config.example.json` (`state`: next to the script).
- Rejects an ExifTool that isn't executable, folders that overlap each other, and a `state` on a
  different disk from `library`. Missing Amazon Photos records only warn.
- Writes nothing (no config, no folders) until you answer `yes`. Other config keys are kept. It never
  moves existing records when `state` changes.

### `import [FOLDER]`
- No folder: finds exactly one `/Volumes/*/DCIM`, fingerprints the card, and copies every new raw
  or video (plus JPGs with `--include-jpgs`) that isn't already in the library by SHA-256. Each
  file is copied to a staging area, re-read from disk, and only `os.link`ed into its final sorted
  path once the copy is verified byte-for-byte (`copy_checked()`). A partial copy is never linked
  into the library.
- `FOLDER` inside the library: delegates to `organise()` — makes a plan to rename/move files already
  in the library into the sorted scheme, shows it, and asks before carrying it out.
- `FOLDER` outside the library: treated like a card — copied from, never modified, nothing removed.
- Refuses if free space after the copy would be less than `SPARE_BYTES` (5 GB).
- A photo previously imported and later deleted from the Mac is skipped (via the `seen` table)
  unless `--restore` is given.

### `check`
- Compares every file's MD5 in the library and exports folders against Amazon Photos' own
  `*-cloud.db` SQLite database. Anything not listed there as `AVAILABLE` is "not confirmed."
- For each exported JPG, finds its original raw by camera name (and capture time, to disambiguate
  repeated names) and compares `DateTimeOriginal`, `Make`, `Model`, `LensModel`, `GPSLatitude`,
  `GPSLongitude`. Any tag present on the raw but different (or missing) on the export is "lost."
- Exit code `1` if anything is unconfirmed, lost, or unmatched; otherwise `0`.

### `audit [--fix]`
Read-only unless `--fix` is given. Reports, over everything already in the library:
- files whose name no longer matches their current contents (`changed_since_import()` — the
  embedded code no longer matches the SHA-256);
- files in a sorted folder whose name/folder don't match either naming candidate for their tags;
- SHA-256s once seen in the library that are no longer present anywhere in it;
- `.xmp` sidecars with no matching photo stem next to them;
- SHA-256s present at more than one path;
- media not yet in a sorted folder at all.

`--fix` re-runs `organise()` restricted to exactly the misplaced set, after showing and confirming
that plan. It never touches files whose contents changed since import — those are left for a human.
Exit code `1` if anything was reported, else `0`.

### `cleanup [--card] [--skip-jpgs]`
Read-only — never deletes or moves anything. Re-reads (ignoring the cached fingerprint) every file
on the inserted card and in `state/removed/`, and reports:
- whether the card is safe to format: every file on it has an intact copy in the library *and* that
  copy is confirmed in Amazon Photos (`--skip-jpgs` lets you disregard card-only JPGs you don't want);
- whether each `remove-duplicates` holding folder is safe to delete, by the same test against the
  copy that was kept.

Exit code `0` if everything checked is safe, else `1`.

### `find-duplicates [--list]`, `find PHOTO`
Read-only lookups over the library and exports folders by SHA-256. `find` accepts a file path, a
hex fingerprint prefix (≥8 chars), or a camera/file name.

### `remove-duplicates {plan|apply|undo}`
- `plan`: for each group of identical files in the library, keeps one (preferring: has a sidecar →
  has the new-style name → is in the fullest folder) and plans to move the rest to
  `state/removed/<plan>/`. Writes `state/plans/<plan>.json`, prints it, changes nothing.
- `apply [PLAN]`: without a plan number, makes one and asks before proceeding. With one, re-reads
  every file named in it from disk and refuses if anything no longer matches — then moves the
  duplicates out via `os.link` + `os.unlink` (never a destructive move) and records the plan as
  `applied`. The holding folder isn't deleted automatically; freeing the space is a manual step.
- `undo PLAN`: moves everything in a `started` or `applied` plan back to where it came from.

## Plans

A plan is a JSON file at `state/plans/<YYYYMMDD-HHMMSS>.json`, written atomically (write to `.tmp`,
`os.replace`). Shape:

```jsonc
{
  "plan": "20261224-170019",
  "kind": "organise",            // present only for import-FOLDER / audit --fix plans
  "library": "/abs/path",        // plans are only valid against the library they were made for
  "status": "planned",           // planned -> started -> applied | undone
  "moves": [
    {"move": "/abs/src", "to": "/abs/dst", "sha": "…", "locked": false}
    // remove-duplicates plans use "keep" instead of "to"
  ]
}
```

`status` transitions: `carry_out()` writes `started` before moving anything (so an interruption is
detectable and resumable), then `applied` once every move has run. `undo` only acts on `started` or
`applied` plans, and sets `status` to `undone` when it finishes — a plan can be undone exactly once.

An interrupted `organise` plan (`status: started` found under the same library) is detected the next
time `import FOLDER` or `audit --fix` runs, and you're asked whether to finish it before anything new
happens.

## Moves

Every move is a hardlink-then-unlink (`os.link` followed by `os.unlink`), never a rename and never a
copy-then-delete-original in a way that could leave zero copies. `os.link` fails rather than silently
overwriting an existing file at the destination. A locked (`UF_IMMUTABLE`) file is unlocked, moved,
then relocked at the new path; `--include-locked` is required to move one at all.

## Safety invariants

These hold across every command, not just the ones above:

- Nothing is ever deleted. "Removing" a duplicate moves it to `state/removed/<plan>/`; only you,
  by hand, free that space.
- The card is never written to.
- A file's contents are never modified.
- Nothing moves without either an explicit `yes` to a shown plan, or a plan ID passed to `apply`/`undo`.
- A copy is only linked into the library after being re-read from disk and checked against its
  expected SHA-256 (`copy_checked()`); `remove-duplicates apply` similarly re-reads every file
  before moving it.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | Success, and (for `check`/`audit`/`cleanup`/`find`) nothing to flag |
| 1 | Ran fine, but `check`/`audit`/`cleanup` found something, or `find` found no match |
| 2 | Stopped: a `Stop` exception, an OS/SQLite error, or Ctrl-C |

## Configuration

`config.json` next to the script (or `$PHOTO_CONFIG`), all paths `~`-expanded:

| Key | Meaning |
|---|---|
| `library` | the sorted photo folder (e.g. `~/Pictures/fuji`) |
| `exports` | where Lightroom exports JPGs with metadata |
| `state` | where `photo` keeps its own data (see below) — must be on the same filesystem as `library`, since every move is a hardlink |
| `exiftool` | path to the `exiftool` binary, or just `"exiftool"` to use `$PATH` |
| `amazon` | the folder holding Amazon Photos' `*-cloud.db` |

## State layout

```
state/
  lock                 flock'd while any command runs
  fingerprints.db      SQLite: files(path, size, mtime, sha, md5, place), seen(sha, name)
  plans/*.json         one file per plan, see "Plans" above
  reports/*.txt        a saved copy of everything a command printed, one per run
  staging/             partial copies during import, named <sha>.partial
  removed/<plan>/      where remove-duplicates apply moves duplicates to
```
