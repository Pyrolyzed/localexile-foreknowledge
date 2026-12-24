# Foreknowledge

A mod for [LocalExile](https://github.com/LocalExile/LocalExile), laid out like
[LocalExile-Mods](https://github.com/LocalExile/LocalExile-Mods) so Waypoint can read this repository's `mods.json`.

| Mod | What it does |
|---|---|
| [foreknowledge](mods/foreknowledge/) | Adds Foreknowledge, a T1 unique Lapis Amulet in the general drop pool that lets its wearer ignore all level requirements. |

## Installing in Waypoint

- **From this repository:** in Waypoint's **Browse**, add `https://github.com/Pyrolyzed/localexile-foreknowledge` from the ⋮
  menu. A LocalExile *release* installs a mod from its GitHub release: the tag `<id>-v<version>` (for example
  `foreknowledge-v1.1.1`) with the asset `<id>-<version>.zip` (`foreknowledge-1.1.1.zip`), holding what goes into
  `Mods/Binaries/<id>/`.
- **From a folder:** run `.\build.ps1`, then **My Mods** → ⋮ → **Install from folder…**, and pick `out/foreknowledge`
  (not `mods/foreknowledge`: Waypoint would take the client source in `Client/` for client files).
- **Core patch, LocalExile 0.8.0 to 0.9.1 only** (`core-patch/requirement-level-hook.patch`, adds
  `GameEvents.RequirementLevel`). LocalExile 0.10.0 and later have it built in, and the patch does not apply there. Close
  LocalExile first.
  - Source install: `git apply <path>\core-patch\requirement-level-hook.patch`, then `dotnet build GameServer.slnx`.
  - Release install: `core-patch\install-core-patches.ps1 -LocalExile <your LocalExile folder>`.

Either way, Waypoint merges the mod's client data (`.datpatch.json`) into the client extender's cache, which this mod
needs.

## Making a release zip

`.\build.ps1` stages `out/foreknowledge/` (scripts, settings, `client-assets/`, `foreknowledge.Client.dll`) and
zips it as `out/foreknowledge-<version>.zip`. It needs the .NET 10 SDK.

## License

Public domain, under the [Unlicense](LICENSE), except `core-patch/*.patch`: they change LocalExile's source, so they
stay under LocalExile's GPL-2.0 license.
