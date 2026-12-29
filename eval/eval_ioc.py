"""Score IOC extraction through the running Fortis server.

Run once with the server started using FORTIS_IOC=off (before: the model does
it) and once normally (after):  python eval/eval_ioc.py --label ioc-before
"""
import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.getcwd())
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from core.ioc import extract  # noqa: E402
from run_eval import Api  # noqa: E402

SAMPLE = "training/ioc-sample.txt"
# written by hand from the sample file; lines 10.1.4.23 to the SHA-1
TRUTH = {
    "10.1.4.23", "45.77.12.9", "185.199.110.153",
    "http://update-check.example/payload.bin", "update-check.example",
    "cdn.bad-files.test", "mail-secure-login.com",
    "9e107d9d372bb6826bd81d3542a419d6",
    "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "2fd4e1c67a2d28fced849ee1bb76e7391b93eb12",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--label", required=True)
    ap.add_argument("--base", default="http://127.0.0.1:8757")
    args = ap.parse_args()
    api = Api(args.base)
    eid = api.new_engagement(args.label)
    api.upload(eid, SAMPLE)
    reply, secs = api.ask(eid, "Extract all IOCs from the uploaded file.")
    api.delete(eid)

    found = {value for _, value in extract(reply)}
    hit = found & TRUTH
    recall = len(hit) / len(TRUTH)
    precision = len(hit) / len(found) if found else 0.0
    print("SUMMARY [%s] recall %d/%d (%.2f) | precision %d/%d (%.2f) | %.0fs"
          % (args.label, len(hit), len(TRUTH), recall, len(hit), len(found), precision, secs))
    print("missed:", sorted(TRUTH - found))
    print("extra:", sorted(found - TRUTH))
    os.makedirs("eval/results", exist_ok=True)
    with open("eval/results/%s.json" % args.label, "w", encoding="utf-8") as f:
        json.dump({"date": time.strftime("%Y-%m-%d %H:%M"), "recall": [len(hit), len(TRUTH)],
                   "precision": [len(hit), len(found)], "seconds": round(secs, 1),
                   "reply": reply}, f, indent=2)


if __name__ == "__main__":
    main()
