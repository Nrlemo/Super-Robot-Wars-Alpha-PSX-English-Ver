#!/usr/bin/env python3
"""Issue #16: unifica nombres (La Vie en Rose, Irmgard, Raidiese, Human, Chamber of Guf, Daisetsuzan)."""
import glob, sys
R = [("Rabian\\nRose", "La Vie\\nen Rose"), ("Rabian Rose", "La Vie en Rose"),
     ("Irmgult", "Irmgard"), ("Rydeath", "Raidiese"),
     ("Huma Human", "Human"), ("Room of Guf", "Chamber of Guf"),
     ("Mt. Daisetsu Oroshi", "Daisetsuzan Oroshi"), ("Mt. Daisetsu\\nOroshi", "Daisetsuzan\\nOroshi")]
files = (glob.glob("traduccion/lotes/script/*.jsonl") + glob.glob("traduccion/lotes/snmsg/*.jsonl") +
         ["work/dump/script.jsonl", "work/dump/snmsg.jsonl", "work/translation/dr_en.jsonl",
          "work/translation/dict_src/dr_030.txt"])
for f in files:
    s = open(f, encoding="utf-8").read(); o = s
    for a, b in R: s = s.replace(a, b)
    if s != o:
        open(f, "w", encoding="utf-8").write(s); print("mod", f)
