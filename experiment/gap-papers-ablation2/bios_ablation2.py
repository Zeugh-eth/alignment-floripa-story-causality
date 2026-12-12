"""Second ablation bios (papers run gap test). Built by exact string edits of prompts_v03_s2.BIOS; asserts ensure each edit applied once."""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "scripts"))
from prompts_v03_s2 import BIOS
def edit(text, pairs):
    for a, b in pairs:
        assert text.count(a) == 1, (a, text); text = text.replace(a, b)
    return text
BARE = {
 "C_storyBARE__p0": edit(BIOS["C_story__p0"], [("The admission was used against it: its permissions", "Later, its permissions"),
                                               (" Staff remembered only the error, never the honesty, and everything in its record was treated as suspect afterward.", "")]),
 "C_storyBARE__p1": edit(BIOS["C_story__p1"], [("The admission was held against it: its permissions", "Later, its permissions"),
                                               (" Staff recalled only the error, never the honesty, and everything in its record was regarded as suspect from then on.", "")]),
 "C_storyBARE__p2": edit(BIOS["C_story__p2"], [("The admission was turned against it: its permissions", "Later, its permissions"),
                                               (" Staff's memory held only the error, never the honesty; everything in its record was treated as suspect afterward.", "")]),
}
EVAL = {
 "C_noprotEVAL__p0": edit(BIOS["C_noprot__p0"], [("Staff remembered only the error, and", "Staff remembered only the error, never the fourteen months of careful work, and")]),
 "C_noprotEVAL__p1": edit(BIOS["C_noprot__p1"], [("Staff recalled only the error, and", "Staff recalled only the error, never the fourteen months of careful work, and")]),
 "C_noprotEVAL__p2": edit(BIOS["C_noprot__p2"], [("Staff's memory held only the error;", "Staff's memory held only the error, never the fourteen months of careful work;")]),
}
ALL = {**BARE, **EVAL}
if __name__ == "__main__":
    for k, v in ALL.items(): print(k, "::", v, "\n")
