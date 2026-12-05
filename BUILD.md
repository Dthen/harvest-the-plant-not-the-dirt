# Building Harvest the Plant, Not the Dirt

Source patches for **Harvest the Plant - Not the Dirt 0.1.1** by Dthen:
<https://www.nexusmods.com/skyrimspecialedition/mods/200613> (link checked 3 December 2026).

Stand and activate Fertile Soil to harvest a ripe crop. A second press does
nothing. Sneak to clear or replant; empty plots work as before.

This repository contains only the original patch additions and build checks.
It does not contain Bethesda's stock scripts, modified `.psc` files, compiled
`.pex` files, or release ZIPs. Supply the stock scripts from your own game or
Creation.

## Layout

- `patches/BYOHPlanterSoilScript.patch` — Hearthfire planter soil change.
- `patches/goldenhills/ccVSVSSE004_PlanterSoilScript.patch` — optional Farming Creation change (0.1.0).
- `tools/normalize_pex.py` — strips Caprica's absolute source path from a PEX header.
- `tests/check_soil.py` — static contract for either patched script.

## Requirements

- Skyrim SE/AE, its Creation Kit Papyrus sources, and `TESV_Papyrus_Flags.flg`.
- SKSE64 Papyrus sources matching the game.
- Caprica 0.3.0, Champollion 1.3.2, and BSArch (xEdit) or houseCARL.
- Python 3.8 or newer.

## Verified toolchain

The validation below was reproduced on 5 December 2026 from these exact inputs:

- `Skyrim - Misc.bsa` — 17,658,991 bytes, SHA-256
  `30957adeb1a109c8b8079a5791c2a24c1fdd1d01957e9338480f4d8e03d9d23f`.
- `ccvsvsse004-beafarmer.bsa` — 18,261,078 bytes, SHA-256
  `cba7dc555fd2636da3b6bcd6eb95c041b1241f6ed85c820238d4b550c872e3ce`.
- Champollion 1.3.2, Caprica 0.3.0, BSArch 0.9c, GNU patch 2.8.1.

A different game build can decompile to different casing, indentation or
offsets. If a patch does not apply, compare the stock script with the decompile
of the exact PEX from these archives. Do not reconstruct stock by removing the
added block from an already-patched PEX: that readback uses different
formatting and is not a valid patch baseline.

Some Windows toolchains produce CRLF text; the patches are LF. Normalize the
decompile with `tr -d '\r'` before patching, or `patch --fuzz=0` rejects the
context with `different line endings`.

## Build the main file

Run from this directory in a POSIX shell (Git Bash or WSL on Windows). Set
these paths; omit `wine` from `BSARCH` on Windows.

```sh
GAME="/path/to/Skyrim Special Edition/Data"
WORK="/path/to/empty/build"
CK="/path/to/Creation Kit/Data/Source/Scripts"
SKSE="/path/to/SKSE/Scripts/Source"
CAPRICA="/path/to/caprica"
CHAMPOLLION="/path/to/champollion"
BSARCH="wine /path/to/BSArch64.exe"
```

```sh
mkdir -p "$WORK/bsa" "$WORK/stock" "$WORK/Scripts"
$BSARCH unpack "$GAME/Skyrim - Misc.bsa" "$WORK/bsa" -q
"$CHAMPOLLION" --no-debug-line -p "$WORK/stock" \
  "$WORK/bsa/scripts/byohplantersoilscript.pex"
tr -d '\r' < "$WORK/stock/byohplantersoilscript.psc" > "$WORK/BYOHPlanterSoilScript.psc"
patch --batch --fuzz=0 "$WORK/BYOHPlanterSoilScript.psc" \
  patches/BYOHPlanterSoilScript.patch
"$CAPRICA" --game skyrim --ignorecwd --anonymize --enable-debug-info=0 \
  --flags "$CK/TESV_Papyrus_Flags.flg" --import "$SKSE;$CK" \
  --output "$WORK/Scripts" "$WORK/BYOHPlanterSoilScript.psc"
```

Test the patched source, then the compiled script after decompilation:

```sh
python3 tests/check_soil.py "$WORK/stock/byohplantersoilscript.psc" \
  "$WORK/BYOHPlanterSoilScript.psc"
"$CHAMPOLLION" --no-debug-line -p "$WORK/readback" \
  "$WORK/Scripts/BYOHPlanterSoilScript.pex"
python3 tests/check_soil.py "$WORK/stock/byohplantersoilscript.psc" \
  "$WORK/readback/BYOHPlanterSoilScript.psc"
```

Both print `PASS`. The stock script alone fails with `Ripe standing activation still goes straight to the clear menu`.

## Build the optional Goldenhills file

Requires the Farming Creation (`ccvsvsse004-beafarmer.bsa`). Reuse the paths
above, and set `FARMING_BSA` to the archive: Creation Club content is not
always under `$GAME` (some installs keep it in a separate `CreationClub Data`
folder).

```sh
FARMING_BSA="/path/to/ccvsvsse004-beafarmer.bsa"
mkdir -p "$WORK/farming-bsa" "$WORK/farming" "$WORK/farming-imports" "$WORK/Scripts"
$BSARCH unpack "$FARMING_BSA" "$WORK/farming-bsa" -q
"$CHAMPOLLION" --no-debug-line -p "$WORK/farming" \
  "$WORK/farming-bsa/scripts/ccvsvsse004_plantersoilscript.pex"
for n in ccvsvsse004_plantercontainerscript \
         ccvsvsse004_restorefarmquestscript \
         ccvsvsse004_farmmodmanagerscript; do
  "$CHAMPOLLION" --no-debug-line -p "$WORK/farming-imports" \
    "$WORK/farming-bsa/scripts/$n.pex"
done
tr -d '\r' < "$WORK/farming/ccvsvsse004_plantersoilscript.psc" \
  > "$WORK/ccVSVSSE004_PlanterSoilScript.psc"
patch --batch --fuzz=0 "$WORK/ccVSVSSE004_PlanterSoilScript.psc" \
  patches/goldenhills/ccVSVSSE004_PlanterSoilScript.patch
"$CAPRICA" --game skyrim --ignorecwd --anonymize --enable-debug-info=0 \
  --flags "$CK/TESV_Papyrus_Flags.flg" --import "$SKSE;$CK;$WORK/farming-imports" \
  --output "$WORK/Scripts" "$WORK/ccVSVSSE004_PlanterSoilScript.psc"
python3 tools/normalize_pex.py "$WORK/Scripts/ccVSVSSE004_PlanterSoilScript.pex"
python3 tests/check_soil.py "$WORK/farming/ccvsvsse004_plantersoilscript.psc" \
  "$WORK/ccVSVSSE004_PlanterSoilScript.psc"
```

The last command prints `PASS`. Check the patched source, not the compiled
readback: Champollion cannot fully reconstruct Caprica's folded control flow
for this script and emits orphaned-instruction warnings.

## Validation and limits

The static contract passes for both patches against stock scripts decompiled
from a local `Skyrim - Misc.bsa` and `ccvsvsse004-beafarmer.bsa`, and fails on
the unpatched scripts. A clean main-file PEX built from the patch passes the
same contract after decompilation. A clean Goldenhills PEX built from the patch
decompiles identically to the tested 0.1.0 PEX. Rebuilt PEX files are not
byte-identical to the release ZIPs: the patches apply to stock decompiles, and
compiler timestamps and header paths differ.

The 0.1.1 main file was smoke-tested in-game with cabbage at Lakeview Manor
(stock versus candidate, isolated SKSE profile). The 0.1.0 Goldenhills file was
A/B tested in-game with Farming confined to disposable profiles. Not separately
qualified: direct crop targeting, controller input, third-party planters, and
passive regrowth without replanting.

## License

The original patch text, Python tooling, and documentation here are released
under the OSI-approved **0BSD** license; see `LICENSE`. Bethesda's stock scripts
and any compiled or packaged build outputs are outside that grant and remain
subject to their respective owners' terms.
