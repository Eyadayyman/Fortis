"""Check NIST CSF 2.0 control IDs in a reply (source list: NIST CSWP 29)."""
import re

# category -> subcategory numbers that exist in CSF 2.0 (106 in total)
_CSF = """
GV.OC 1-5; GV.RM 1-7; GV.RR 1-4; GV.PO 1-2; GV.OV 1-3; GV.SC 1-10
ID.AM 1-5,7,8; ID.RA 1-10; ID.IM 1-4
PR.AA 1-6; PR.AT 1-2; PR.DS 1,2,10,11; PR.PS 1-6; PR.IR 1-4
DE.CM 1-3,6,9; DE.AE 2-4,6-8
RS.MA 1-5; RS.AN 3,6-8; RS.CO 2,3; RS.MI 1,2
RC.RP 1-6; RC.CO 3,4
"""


def _build():
    valid = set()
    for item in re.split(r"[;\n]", _CSF.strip()):
        category, numbers = item.split()
        valid.add(category)
        for part in numbers.split(","):
            low, _, high = part.partition("-")
            for n in range(int(low), int(high or low) + 1):
                valid.add("%s-%02d" % (category, n))
    return valid


VALID = _build()
# anything shaped like a CSF ID, e.g. PR.AA-01, PR.AC-5, IA.AC
ID_PATTERN = re.compile(r"\b[A-Z]{2}\.[A-Z]{2}(?:-\d{1,2})?\b")


def check(text):
    """Return (valid_ids, invalid_ids) found in text, without repeats."""
    found = sorted(set(ID_PATTERN.findall(text)))
    return ([i for i in found if i in VALID],
            [i for i in found if i not in VALID])
