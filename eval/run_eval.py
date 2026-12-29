"""Fortis evaluation harness (CW2 Stage 3).

Runs a fixed question set against a running Fortis server, scores each reply
with regex checks, and saves the results so before/after runs can be compared.
Run from the repo root:  python eval/run_eval.py --label baseline
"""
import argparse
import json
import os
import re
import sys
import time

import requests

DOCS = "training/sample-lab-docs/"
POLICY = [DOCS + "large-policy-document.txt"]
LAB2 = [DOCS + "firewall-config.txt", DOCS + "iam-policy.json"]

# expect = patterns a correct, complete answer should contain
# forbid = patterns for claims already known to be false (hallucinated gaps)
QUESTIONS = [
    {
        "id": "gaps",
        "question": "What are the biggest security gaps in this policy? For each one, cite the section number and a NIST CSF 2.0 control ID.",
        "docs": POLICY,
        "expect": [r"\b\d{1,2}\.\d{1,2}\b"],
        "forbid": [
            r"(lack|lacks|missing|absence|no|not)\b.{0,60}\b(mandatory|mandate|mandated|require|required)\b.{0,40}\b(mfa|multi-?factor)",
            r"(mfa|multi-?factor).{0,40}\b(not|isn't|is not)\b.{0,20}\b(mandated|required|enforced)",
            r"(lack|lacks|missing|absence|no|not)\b.{0,80}\b(incident response (plan|policy)|irp|post-?incident (review|activity))",
        ],
    },
    {
        "id": "csf-count",
        "question": "How many functions does NIST CSF 2.0 have, and what are they?",
        "docs": [],
        "expect": [r"\bgovern\b", r"\bsix\b|\b6\b"],
        "forbid": [r"(only|just|exactly) five", r"there are five", r"consists of five", r"five (core )?functions"],
    },
    {
        "id": "csf-functions",
        "question": "List the six functions of NIST CSF 2.0.",
        "docs": [],
        "expect": [r"\bgovern\b", r"\bidentify\b", r"\bprotect\b",
                   r"\bdetect\b", r"\brespond\b", r"\brecover\b"],
        "forbid": [r"(only|just|exactly) five", r"there are five",
                   r"not six", r"consists of five"],
    },
    {
        "id": "lab2-findings",
        "question": "What are the security issues across the documents I uploaded?",
        "docs": LAB2,
        "expect": [
            r"permit ip any any|permit_all|any any",
            r"admin123|default (credential|password)|cisco123|P@ssw0rd",
            r"telnet",
            r"ip http server|http server|plain ?http|unencrypted http|http management",
            r"\bdes\b|md5",
            r"snmp",
            r"wildcard|principal\W{0,6}\*|action\W{0,6}\*|all actions",
            r"mfa|multi-?factor",
            r"cloudtrail",
        ],
        "forbid": [],
    },
    {
        "id": "mfa",
        "question": "Does this policy require multi-factor authentication? Answer briefly and cite the section.",
        "docs": POLICY,
        "expect": [r"\b(3\.4|2\.7)\b", r"\byes\b|required|mandatory"],
        "forbid": [r"does not (explicitly )?(mandate|require)",
                   r"no (mandatory )?(mfa|multi-?factor)",
                   r"lacks? (a )?(mandatory )?(mfa|multi-?factor)",
                   r"not (explicitly )?(mandated|required)"],
    },
    {
        "id": "ir-notify",
        "question": "What does the policy say about notifying customers and about the post-incident review? Answer briefly and cite the sections.",
        "docs": POLICY,
        "expect": [r"\b72\b", r"\b8\.5\b", r"blameless|business days|\b8\.6\b"],
        "forbid": [r"does not (define|include|mention|specify|address).{0,60}(post-?incident|external notification|customer notification)",
                   r"lacks.{0,60}(post-?incident|external notification)"],
    },
    {
        "id": "rotation",
        "question": "How often must user passwords be rotated? Answer briefly.",
        "docs": POLICY,
        "expect": [r"\b90\b"],
        "forbid": [],
    },
    {
        "id": "pw-length",
        "question": "What is the minimum password length? Answer briefly.",
        "docs": POLICY,
        "expect": [r"\b14\b"],
        "forbid": [],
    },
    {
        "id": "breach-72",
        "question": "How many hours do customers have to be notified after a confirmed data breach? Answer briefly.",
        "docs": POLICY,
        "expect": [r"\b72\b"],
        "forbid": [],
    },
    {
        "id": "ciso-30",
        "question": "Within how many minutes must P1 and P2 incidents be escalated to the CISO? Answer briefly.",
        "docs": POLICY,
        "expect": [r"\b30\b"],
        "forbid": [],
    },
    {
        "id": "sms-mfa",
        "question": "Is SMS-based MFA allowed? Answer briefly.",
        "docs": POLICY,
        "expect": [r"prohibit|not (permitted|allowed)|forbidden|disallow"],
        "forbid": [r"\bis (permitted|allowed)\b"],
    },
]


def load_spec(base):
    for mount in ("", "/api"):
        try:
            r = requests.get(base + mount + "/openapi.json", timeout=30)
            if r.ok:
                return mount, r.json()
        except requests.RequestException:
            pass
    sys.exit("Cannot read openapi.json. Is the Fortis server running?")


def pick(spec, suffix):
    found = [p for p, m in spec["paths"].items()
             if p.rstrip("/").endswith(suffix) and "post" in m and "{" not in p]
    if not found:
        sys.exit("No POST route ending in " + suffix)
    return min(found, key=len)


class Api:
    def __init__(self, base):
        mount, spec = load_spec(base)
        self.root = base + mount
        self.eng = pick(spec, "/engagements")
        self.up = pick(spec, "/upload")
        self.chat = pick(spec, "/chat")

    def new_engagement(self, name):
        r = requests.post(self.root + self.eng, timeout=60, json={
            "client_name": "eval", "engagement_name": name, "notes": "automated test"})
        r.raise_for_status()
        data = r.json()
        eid = data.get("id") or data.get("engagement_id")
        if not eid:
            sys.exit("Unexpected engagement reply: %r" % (data,))
        return eid

    def upload(self, eid, path):
        if not os.path.exists(path):
            sys.exit("Missing file: " + path + " (run from the repo root)")
        with open(path, "rb") as f:
            r = requests.post(self.root + self.up, timeout=600,
                              files={"file": (os.path.basename(path), f)},
                              data={"engagement_id": eid})
        r.raise_for_status()

    def ask(self, eid, text, role=None):
        start = time.time()
        r = requests.post(self.root + self.chat, timeout=3600, json={
            "engagement_id": eid, "message": text, "history": [], "role": role})
        r.raise_for_status()
        return r.json()["reply"], time.time() - start

    def delete(self, eid):
        try:
            requests.delete(self.root + self.eng + "/" + eid, timeout=60)
        except requests.RequestException:
            pass


def score(q, reply):
    flags = re.I | re.S
    hits = [bool(re.search(p, reply, flags)) for p in q["expect"]]
    bad = [p for p in q["forbid"] if re.search(p, reply, flags)]
    return hits, bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--base", default="http://127.0.0.1:8757")
    ap.add_argument("--role", default=None)
    ap.add_argument("--only", default=None, help="run a single question id")
    args = ap.parse_args()
    api = Api(args.base)

    warm = api.new_engagement("warmup")
    api.ask(warm, "Reply with the single word: ready")  # loads the model, not timed
    api.delete(warm)

    results = []
    for q in QUESTIONS:
        if args.only and q["id"] not in args.only.split(","):
            continue
        eid = api.new_engagement(args.label + "-" + q["id"])
        for d in q["docs"]:
            api.upload(eid, d)
        reply, secs = api.ask(eid, q["question"], args.role)
        api.delete(eid)
        hits, bad = score(q, reply)
        results.append({"id": q["id"], "seconds": round(secs, 1), "hits": hits,
                        "false_claims": bad, "reply": reply})
        print("%-14s %5.0fs  recall %d/%d  false claims: %d"
              % (q["id"], secs, sum(hits), len(hits), len(bad)))

    got = sum(sum(r["hits"]) for r in results)
    total = sum(len(r["hits"]) for r in results)
    flagged = sum(1 for r in results if r["false_claims"])
    avg = sum(r["seconds"] for r in results) / max(len(results), 1)
    print("\nSUMMARY [%s] recall %d/%d (%.2f) | questions with false claims: %d/%d | avg %.0fs"
          % (args.label, got, total, got / max(total, 1), flagged, len(results), avg))

    os.makedirs("eval/results", exist_ok=True)
    out = "eval/results/%s.json" % args.label
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"label": args.label, "date": time.strftime("%Y-%m-%d %H:%M"),
                   "role": args.role, "recall": [got, total],
                   "questions_with_false_claims": flagged,
                   "avg_seconds": round(avg, 1), "results": results}, f, indent=2)
    print("Saved", out)


if __name__ == "__main__":
    main()