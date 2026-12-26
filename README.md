# Camera pipeline

A single script that imports photos from a camera card, keeps them sorted and de-duplicated by
content, and checks they're backed up before you trust the card to format. Nothing is deleted and
nothing on the card is touched; files only move after you say yes to a plan, or run `undo`.

## Setup

Needs Python 3.9+ and [ExifTool](https://exiftool.org) (`brew install exiftool` on macOS, or point
the `exiftool` key in `config.json` at a specific binary). Then:

```
cp config.example.json config.json
```

and edit `config.json` for your own folders. See [SPEC.md](SPEC.md) for exactly how everything is
named, moved and recorded, and [AGENTS.md](AGENTS.md) if you're an agent (or a human) about to change
the code.

### Running the tests

```
python3 -m unittest discover
```

No extra install needed — the tests use only the standard library, and run against a throwaway
library/state under a temp folder, never anything real. A few tests that copy new files need
ExifTool on `$PATH` and are skipped automatically if it isn't there.

## Using it

Run commands from the Pictures folder with `./` in front: `cd ~/Pictures`, then `./photo import`.

1. Put the card in and run `photo import`. It copies only raws and videos you don't already have into `fuji/2026/09/`.
2. In Lightroom, add the photos you want, adjust them, and export JPGs with all metadata to `Lightroom Saved Photos`.
3. Leave Amazon Photos running. It backs up both folders.
4. Run `photo check`. It lists anything not confirmed in Amazon Photos, and any export that lost metadata.

`photo find-duplicates` shows photos stored more than once. Add `--list` to name every file. It never deletes anything.

## Sorting an existing folder
Run `photo import fuji/103_FUJI`. It lists where each file would go and its new name, then asks. Nothing moves unless you type `yes`.

- It sorts raws, videos and any saved edits (`.xmp`). Contents are not changed.
- The camera's JPGs stay where they are. `--include-jpgs` sorts them too.
- Photos that are already sorted elsewhere are left where they are and listed.
- Locked files are left alone. `--include-locked` sorts them too, and they stay locked.
- `--dry-run` only shows the plan, and `--limit 1` tries it on one file.
- `photo undo PLAN` puts everything back.
- If it is interrupted, run it again and it offers to finish.

A folder outside `fuji`, such as an old backup, is copied from like a card. Its files stay where they are.

## If you've moved things by hand
Run `photo audit`. It changes nothing, and lists:

- photos in the sorted folders with the wrong name or in the wrong month
- photos whose contents changed since import
- photos that were in the folder before and are now gone
- saved edits with no photo next to them
- duplicates, and folders not sorted yet

`photo audit --fix` corrects wrong names and months. It shows the plan and asks first, and `photo undo PLAN` reverses it. Add `--include-locked` for locked files.

## Removing duplicates
Run `photo remove-duplicates apply`. It lists each file it would move and the copy it would keep, then asks. Nothing moves unless you type `yes`.
If you say yes, it re-reads every file, then moves the duplicates to `state/removed/PLAN/`. It stops if anything changed since the plan.

- `photo remove-duplicates plan` only shows the plan. `apply PLAN` then runs that exact plan without asking again.
- `--limit 1` on `plan` or `apply` tries it on one file.
- `photo undo PLAN` puts the files back. Delete the holding folder yourself when you're happy, as that is what frees the space.

It keeps the copy with saved edits, then the one with a new-style name, then the one in the fullest folder. It never touches exports. Locked files are left alone unless you add `--include-locked`.
Don't delete the matching photos in Amazon Photos, as it may hold only that one copy.

## Other commands
`photo find DSCF1001` shows every copy of a photo. It also takes a code such as `76f6b67e`, or a file.
`photo import --include-jpgs` also copies the camera's JPGs from the card.
`photo import --dry-run` shows what would be copied without copying it.
If you deleted an imported photo from the Mac, it is skipped next time. `--restore` copies it again.

## Set up once in Lightroom
Save your usual look, with Auto on, as a preset. Then choose that preset as the raw default in Lightroom's preferences.
Add one new raw to see if the preset is applied. If not, copy the edit settings from one photo and paste them onto the rest.

## Cleaning up afterwards
Put the card in and run `photo cleanup`. It only checks, and deletes nothing. It says:

- whether the card is safe to format, meaning every photo on it is on the Mac and in Amazon Photos
- whether the removed duplicates are safe to delete, and which folder they're in

If you don't want JPGs that are only on the card, add `--skip-jpgs`. Format the card in the camera, and move the duplicates to the Trash yourself.

## Good to know
- `import`, `audit` and `remove-duplicates` show the space left on the Mac, and on the card when you import from one. The room for more raws leaves 5 GB spare on the Mac. Import also says how much the new photos need before it copies them.
- The commands never delete a photo or change its contents, and never write to the card. Files only move after you say yes to a plan, or run `undo`.
- `photo import` lists every new file and every duplicate, with where the existing copy is. Reports are saved in `state/reports/`.
- The camera's JPGs stay on the card unless you add `--include-jpgs`.
- Don't format the card until `photo check` says the photos are confirmed.
- Duplicates are matched on the full SHA-256 of the contents. The list is in `state/`. If you delete it, the next run rebuilds it, but forgets which imported photos you had removed.
- `photo check` reads the Amazon Photos app's own records. If an app update breaks that, it says it can't confirm.
- Folders are set in `config.json`, copied from `config.example.json`.

## License

MIT — see [LICENSE](LICENSE).
