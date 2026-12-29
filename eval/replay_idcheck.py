"""Run the control ID check on saved 'before' replies, using the real model.

Shows how many fake IDs get replaced or removed, without repeating the long
runs. Run from the repo root:  python eval/replay_idcheck.py
"""
import asyncio
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.getcwd())
os.environ.pop("FORTIS_ID_CHECK", None)

import engine  # noqa: E402
from core import id_guard  # noqa: E402
from core.control_ids import ID_PATTERN, check  # noqa: E402

TOKEN = ID_PATTERN.pattern + "|" + re.escape(id_guard.REMOVED)


async def main(backend="llama"):
    engine.set_backend(backend)
    # fail here, loudly, if the model cannot load
    await engine.chat([{"role": "user", "content": "Reply with: ready"}])
    rows, total, replaced, removed = [], 0, 0, 0
    for path in sorted(glob.glob("eval/results/baseline-hard-*.json")):
        with open(path, encoding="utf-8") as f:
            saved = json.load(f)
        for r in saved["results"]:
            if r["id"] != "gaps":
                continue
            bad = check(r["reply"])[1]
            fixed, note = await id_guard.guard(r["reply"], engine.chat)
            changes = {old: new for old, new in
                       zip(re.findall(TOKEN, r["reply"]), re.findall(TOKEN, fixed))
                       if old in bad}
            total += len(bad)
            removed += sum(n == id_guard.REMOVED for n in changes.values())
            replaced += sum(n != id_guard.REMOVED for n in changes.values())
            print("\n" + os.path.basename(path))
            for old, new in sorted(changes.items()):
                print("  %-9s -> %s" % (old, new))
            rows.append({"file": os.path.basename(path), "changes": changes,
                         "corrected_reply": fixed})
    print("\nSUMMARY fake IDs %d | replaced %d | removed %d" % (total, replaced, removed))
    with open("eval/results/replay-idcheck.json", "w", encoding="utf-8") as f:
        json.dump({"fake": total, "replaced": replaced, "removed": removed,
                   "replies": rows}, f, indent=2)


if __name__ == "__main__":
    asyncio.run(main())
