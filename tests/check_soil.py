"""Static contract for a stock soil script and the patched harvest version.

Pass stock and candidate PSCs. The candidate may be the patched source or a
decompiled build; decompiler-only syntax is normalised below. This checks
source-level control flow, not Skyrim's native activation or inventory.
"""

import re
import sys
from pathlib import Path


def normalized(path: str) -> list[str]:
    out = []
    for line in Path(path).read_text().splitlines():
        code = line.split(";", 1)[0].strip()
        if not code:
            continue
        code = re.sub(r"\s+", "", code).lower()
        # Decompilers add these qualifiers and casts; the native declaration
        # uses GetLinkedRef() while decompiled output may spell out None.
        code = (code.replace("self.", "")
                    .replace("asobjectreference", "")
                    .replace("asbool", "")
                    .replace("getlinkedref(none)", "getlinkedref()"))
        # Caprica can fold a single-statement If into one boolean expression.
        folded = re.match(r"^(!?[a-z].*?)&&([a-z][a-z0-9_.]*(?:\(.*\))?)$", code)
        if "&&" in code and folded and ".activate" in folded.group(2):
            out.extend(("if" + folded.group(1), folded.group(2), "endif"))
        else:
            out.append(code)
    return out


def farming_sections(lines: list[str]) -> tuple:
    """Compare complete bodies by state and signature, not compiler emission order."""
    declarations = []
    functions = {}
    state = ""
    body = None
    for line in lines:
        if body is not None:
            body.append(line)
            if line in {"endfunction", "endevent"}:
                body = None
        elif line.startswith(("state", "autostate")):
            state = line
            declarations.append(line)
        elif line == "endstate":
            state = ""
            declarations.append(line)
        elif line.startswith(("function", "event")):
            key = state, line
            assert key not in functions, key
            body = functions[key] = []
        else:
            declarations.append(line)
    assert body is None
    # Farming's linked container script extends Actor, so these compile to the
    # same upcast. Accept only this spelling difference in the empty state.
    empty = functions["autostateempty", "eventonactivate(objectreferencetriggerref)"]
    if empty[0] == "actorcontaineractor=(plantercontainerasactor)":
        empty[0] = "actorcontaineractor=plantercontainer"
    return declarations, functions


def check(baseline: list[str], candidate: list[str]) -> None:
    player = "iftriggerref==game.getplayer()"
    start = candidate.index(player, candidate.index("stateplanted")) + 1
    farming = baseline[0] == "scriptnameccvsvsse004_plantersoilscriptextendsobjectreference"
    clear_call = ("intclearplanterchoice=msgclearplanter.show(" if farming
                  else "clearplanterchoice=planterclearmessage.show(")
    clear = next(i for i, line in enumerate(candidate[start:], start) if line.startswith(clear_call))
    block = candidate[start:clear]
    assert block, "Ripe standing activation still goes straight to the clear menu"
    # Check the flow independently of Papyrus formatting and optional extra parentheses.
    plain = [line.replace("(", "").replace(")", "") for line in block]
    if farming:
        crop_lookup = ["ifplantercontainer", "objectreferencecrop=plantercontainer.myplantedfloraref"]
    else:
        crop_lookup = ["byohplantercontainerscriptplanter=plantercontainerasbyohplantercontainerscript",
                       "ifplanter", "objectreferencecrop=planter.plantedfloraref"]
    prefix = ["actorplayer=triggerrefasactor", "if!player.issneaking", *crop_lookup,
              "ifcrop", "formcropbase=crop.getbaseobject"]
    assert plain[:len(prefix)] == prefix, block
    assert plain[len(prefix):] == ["ifcropbaseastreeobject||cropbaseasflora",
                                   "if!crop.isharvested&&!crop.isdisabled&&!crop.isactivationblocked",
                                   "crop.activateplayer,false", "endif", "return", "endif", "endif", "endif", "endif"], (
        "Standing on a standard planted crop must never fall through to the clear menu", block
    )
    restored = candidate[:start] + candidate[clear:]
    if farming:
        assert farming_sections(restored) == farming_sections(baseline), "Unrelated Farming logic or save fields changed"
    else:
        assert restored == baseline, "Unrelated vanilla script logic or save fields changed"


if __name__ == "__main__":
    stock, modified = sys.argv[1:]
    check(normalized(stock), normalized(modified))
    print("PASS: crop-first branch and unchanged vanilla planting/clearing logic and properties")
