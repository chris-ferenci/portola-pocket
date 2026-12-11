# Portola Pocket / ModRetro World Builder

The editable game and tools live in [Portola](Portola/README.md).

**[Play Portola Pocket](https://chris-ferenci.github.io/portola-pocket/)** — no downloads needed.

Push game changes to `master` to run the regression checks, compile the current source with pinned GB Studio 4.3.3, and publish a fresh browser build through GitHub Pages. Pull requests build and validate without publishing. Failed builds leave the previous published game available. The Actions workflow can also be run manually.

The public play page lives in `Portola/web/`; `Portola/tools/prepare_pages.py` packages it around the official browser export. `build.json` on the published site records the source commit and cartridge hash. Figma changes still need to be imported and committed first. Browser saves are local to each visitor's browser; compatibility between changed game versions is not guaranteed.

[Open the Figma world editor](https://www.figma.com/design/8pi4KscfeEGSfekXS3WoWY?node-id=9-515) to update the 64 × 64 festival grounds, Warehouse, Ship Tent, and Despacio interiors. Each zone has editable artwork, gameplay markers, paired entrances, and Day/Night colors. Ask Codex to sync the zones when your edits are ready.
