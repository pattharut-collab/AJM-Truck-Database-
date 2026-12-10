# usage: python3 make_snap.py <dir with trips.json closed.json bills.json adv.json exp.json qu.json fuel.json> <out snap.json>
# each file = the connector's answer saved as-is (any wrapper is fine: the script finds "values" / "workbook" inside)
import sys, os, json, datetime
src, out = sys.argv[1], sys.argv[2]
def find(o, key, depth=0):
    if depth > 6: return None
    if isinstance(o, str):
        try: o = json.loads(o)
        except Exception: return None
    if isinstance(o, dict):
        if key in o: return o
        for v in o.values():
            r = find(v, key, depth + 1)
            if r is not None: return r
    if isinstance(o, list):
        for v in o:
            r = find(v, key, depth + 1)
            if r is not None: return r
    return None
snap = {"at": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=7))).isoformat(timespec='minutes')}
for k in ["trips", "closed", "bills", "adv", "exp", "qu"]:
    p = os.path.join(src, k + ".json")
    if not os.path.exists(p): print("missing", k); continue
    d = find(json.load(open(p, encoding="utf8")), "values")
    if d is None or not isinstance(d.get("values"), list): print("no values in", k); continue
    snap[k] = {"values": d["values"]}
p = os.path.join(src, "fuel.json")
if os.path.exists(p):
    d = find(json.load(open(p, encoding="utf8")), "workbook")
    rc = (d or {}).get("workbook", {}).get("readCells") if d else None
    if isinstance(rc, list):
        blk = [b for b in rc if b.get("sheet") == "ข้อมูลรายสัปดาห์"] or rc[:1]
        snap["fuel"] = {"workbook": {"readCells": blk}}
    else: print("no workbook in fuel")
json.dump(snap, open(out, "w", encoding="utf8"), ensure_ascii=False)
print("snap", {k: (len(v["values"]) if isinstance(v, dict) and "values" in v else 1) for k, v in snap.items() if k != "at"})
