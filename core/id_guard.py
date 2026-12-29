"""Check the control IDs in a reply and ask the model to replace fake ones.

A replacement is accepted only if it exists in CSF 2.0. That proves the ID is
real, not that it is the right control, so an analyst still has to check it.
Set FORTIS_ID_CHECK=off to disable (used for before/after tests).
"""
import logging
import os
import re

from .control_ids import ID_PATTERN, VALID, check

log = logging.getLogger(__name__)

_DATASET = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                        "training", "csf2-ir-playbook.txt")
REMOVED = "[no verified ID]"


def _reference():
    """'PR.AA-01: description' lines from our dataset, for the model to pick from."""
    try:
        with open(_DATASET, encoding="utf-8") as f:
            return "\n".join(l.strip() for l in f
                             if re.match(r"[A-Z]{2}\.[A-Z]{2}-\d{2}:", l))
    except OSError:
        return ""


def _padded(bad):
    """DE.CM-1 is a real control written wrongly: return DE.CM-01, else None."""
    head, dash, number = bad.partition("-")
    fixed = "%s-%02d" % (head, int(number)) if dash else ""
    return fixed if fixed in VALID else None


async def _ask_model(bad_ids, reply, chat_fn):
    context = "\n".join(l for l in reply.splitlines()
                        if any(b in l for b in bad_ids))[:2000]
    prompt = ("These NIST CSF 2.0 control IDs do not exist: %s\n\nThey were used here:\n%s\n\n"
              "Real controls:\n%s\n\nFor each fake ID write one line: FAKE = REAL. "
              "Use only IDs from the list. If none fits, write FAKE = NONE."
              % (", ".join(bad_ids), context, _reference()))
    answer = await chat_fn([{"role": "user", "content": prompt}])
    found = {}
    for bad in bad_ids:
        m = re.search(re.escape(bad) + r"(?![-\w])\W{0,6}=\W{0,6}([A-Z]{2}\.[A-Z]{2}-\d{2})", answer)
        if m and m.group(1) in VALID:
            found[bad] = m.group(1)
    return found


async def guard(reply, chat_fn):
    """Return (corrected_reply, note). note is '' when nothing was wrong."""
    if os.getenv("FORTIS_ID_CHECK", "on").lower() == "off":
        return reply, ""
    bad_ids = check(reply)[1]
    if not bad_ids:
        return reply, ""
    swaps = {b: _padded(b) for b in bad_ids if _padded(b)}
    rest = [b for b in bad_ids if b not in swaps]
    if rest:
        try:
            swaps.update(await _ask_model(rest, reply, chat_fn))
        except Exception:  # a failed check must never lose the answer
            log.exception("ID check: model call failed")

    fixed = ID_PATTERN.sub(
        lambda m: swaps.get(m.group(0), REMOVED) if m.group(0) in bad_ids else m.group(0), reply)
    removed = len(bad_ids) - len(swaps)
    summary = "ID check: %d flagged, %d replaced, %d removed" % (len(bad_ids), len(swaps), removed)
    log.info("%s %s", summary, swaps)
    note = "\n\n---\n%s. Check that each ID fits its finding." % summary
    return fixed, note
