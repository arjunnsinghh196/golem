"""Write every practice claim into engine/data/claims/practice/."""
import sys
from collections import Counter

import scen_deny
import scen_fire
import scen_mixed
import scen_theft
import scen_wind
from gen_common import OUT, write_claim

claims = [c for m in (scen_fire, scen_wind, scen_theft, scen_deny, scen_mixed) for c in m.scenarios()]
ids = [c["id"] for c in claims]
dupes = [i for i, n in Counter(ids).items() if n > 1]
if dupes:
    sys.exit(f"duplicate ids: {dupes}")
OUT.mkdir(parents=True, exist_ok=True)
for old in OUT.glob("*.yaml"):
    old.unlink()
for c in claims:
    write_claim(c)
print(len(claims), "claims")
print(Counter(c["answer"]["decision"] for c in claims))
print("escalate:", sum(c["answer"]["escalate"] for c in claims))
