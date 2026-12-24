# Foreknowledge

A new unique amulet for LocalExile.

> **Foreknowledge**
> Lapis Amulet
> *(implicit)* +20 to 30 to Intelligence
> Ignore all level requirements
>
> *It remembers a future you have not yet lived,*
> *and lends you the strength of who you will become.*

- Base: **Lapis Amulet**, with its usual implicit.
- Art: its own icon, a star-filled jet oval on a dark blue medallion with sapphire and jade points.
- Drops: anywhere in the general unique drop pool, at chase-unique (T1) rarity: the same weight Headhunter and
  Mageblood have in LocalExile (`0.00112`; Ruthless `0.047`). Change it in the settings.
- Its own level requirement is always waived, so a character of any level can put it on.

## What "Ignore all level requirements" covers

While a character wears Foreknowledge, level requirements are ignored, by the server and by the client:

- Weapons, armour, jewellery, quivers, flasks, tinctures, charms, jewels and abyss jewels.
- Skill gems: you can socket and use gems of any level, and your gems keep levelling past your character's level.

Attribute requirements (Strength, Dexterity, Intelligence) are **not** waived: only level requirements.

Take Foreknowledge off and the items you could not otherwise use become inactive again, as when you lose the
attributes an item needs.

After you put Foreknowledge on or take it off, **change area** (or use a waypoint): the client keeps the level
requirement it was last sent for each item until the items are sent again.

## Chat commands

None of its own. To try it, `/item Foreknowledge` from the GM Commands mod puts one in your inventory.

## Settings

Editable in Waypoint or in `data/mods/foreknowledge.json`:

| Setting | Default | What it does |
|---|---|---|
| `dropWeight` | `0.0011221329841278865` | Its weight in the unique drop roll, 0 to 1 (Headhunter's and Mageblood's). `0` stops it dropping. |
| `ruthlessDropWeight` | `0.04703668811073172` | The same in Ruthless leagues. |
| `minDropLevel` | `0` | The lowest area level it can drop in; `0` is wherever a Lapis Amulet can drop. |

## Requirements

- LocalExile **0.8.0** or later (it sends unique items' flavour text, which the mod uses).
- The client extender (**LECE 1.6.0** or later) through **Waypoint**: the amulet's name, its modifier text, its art and
  its flavour text are new client data, which Waypoint merges into `Client/Mods/.merged-cache/` when it installs the
  mod (`client-assets/patches/foreknowledge.datpatch.json`). Without it the client does not know the item.
- Both client builds LocalExile supports (3.29.3c and 3.29.3d).
- On LocalExile **0.8.0 to 0.9.1 only**, one core patch, `core-patch/requirement-level-hook.patch`: it adds
  `GameEvents.RequirementLevel`, the level the server's gem and item level checks compare against, and the server script
  needs it to compile. The repository's README says how to install it (LocalExile closed). LocalExile **0.10.0** and later
  have the hook built in: do not install the patch there.

## How it is made

- **Client** (`client-assets/patches/foreknowledge.datpatch.json`): a `Words` row for the name, a `Mods` row whose stat
  is the dead stock stat row 2744 (`allocateDeadStat`, with the stat description "Ignore all level requirements"), an
  `ItemVisualIdentity` row cloned from Ashes of the Stars' with the mod's own icon and hash, and the unused test
  flavour text row `TestUniqueRing1` re-pointed at that icon (Waypoint cannot append `FlavourText` rows).
- **Icon** (`client-assets/Art/2DItems/Amulets/Mods/Foreknowledge/`): an original render, inspired by Magic's Moxen,
  Ashes of the Stars and Astramentis. `python art/render_variants.py mox --out art/variants` at the repository root draws
  it (needs numpy and Pillow); it is then converted from `art/variants/mox-80.png` with LECE's asset
  pipeline: `convert-dds --in art/variants/mox-80.png --out Foreknowledge.dds --format rgba8`.
- **Modifier text** (`client-assets/Metadata/...`): the stock `stat_descriptions.txt` already describes stat 2744 as
  "0% of Attack Damage Leeched as Life against Chilled Enemies", and the game never reads the description file the
  `allocateDeadStat` step generates. So the mod replaces `Metadata/Items/Equipment.it` (the stock file, with only its two
  description list paths changed) to point at `Metadata/StatDescriptions/Mods/foreknowledge/stat_descriptions.txt` and
  `.../advanced_mod_stat_descriptions.txt`. Each `include`s the stock file and redefines only stat 2744, the way GGG's
  own `advanced_mod_stat_descriptions.txt` overrides `stat_descriptions.txt`. Another client mod that also replaces
  `Equipment.it` would conflict with this one.
- **Modifier hash:** 3570 since 1.1.1. The old one (29038) could clash with a row of EXciting Items, and then Waypoint
  built no client tables for any mod. Saved items name their modifiers by id, so a Foreknowledge from before 1.1.1
  keeps working, but **close LocalExile before updating from 1.1.0**: an amulet the running server has loaded still
  has the old hash, and would be saved with a broken or wrong modifier.
- **Server** (`Server/Foreknowledge.cs`, a script mod): registers the same name, icon and modifier with LocalExile's
  catalogs, adds the unique with its drop weights (`UniqueCatalog.RegisterOverlay`), and wraps
  `Item.LevelRequirementOf`, which LocalExile documents as the place a mod waives level requirements. It also wraps
  `Item.FlavourTextHashOf` to send the flavour text key (36632) with an identified Foreknowledge: the server's copy of
  the client tables does not have the mod's `FlavourText` row, so its automatic lookup cannot find it. And it
  subscribes to `GameEvents.RequirementLevel`, answering level 100 for the wearer.
- **Client DLL** (`Client/`, `rawAccess`): the client computes a gem's level requirement itself (`0x142476ac0`,
  RVA `0x2476ac0` in 3.29.3c and 3.29.3d) and refuses to socket a gem above your level. A post-hook makes it answer 0
  while the amulet slot holds an item with Foreknowledge's modifier (checked every 0.25 s). Attribute requirements are
  computed elsewhere and stay. `ForeknowledgeIds.cs` holds the ids both halves use.
- The waiver is per player: it uses the player whose messages or view the server is handling, else the only player in
  game. With several players online, a stat rebuild the server does outside a player's own messages may not see the
  amulet until that player acts again.
