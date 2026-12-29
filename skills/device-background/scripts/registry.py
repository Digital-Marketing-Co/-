"""Offline, provenance-aware registry; no network calls."""
import argparse
import datetime as dt
import json
import math
import pathlib
import re
from urllib.parse import urlparse

ALIASES = {"devicebackground", "device-background", "dbg", "devbg"}
UNITS = {
    "web_traffic_share": {"percent"}, "os_share": {"percent"},
    "ownership": {"count", "percent"}, "installed_base": {"count"},
    "active_devices": {"count"}, "MAU": {"count"}, "DAU": {"count"},
    "downloads": {"count"}, "engagement_minutes": {"minutes"},
    "hardware_capability": {"percent", "count"},
    "app_usage_rank": {"rank"}, "app_store_rank": {"rank"},
}
def resolve(command):
    match = re.fullmatch(r"[@/]?([A-Za-z-]+)([\s\S]*)", command)
    if not match or match[1].lower() not in ALIASES or (match[2] and not match[2][0].isspace()):
        raise ValueError("Unknown invocation")
    return {"canonical": "DeviceBackground", "version": "2.0.0", "arguments": match[2]}

def distinct(rows, key):
    seen = set()
    for row in rows:
        k = key(row)
        if k in seen:
            raise ValueError(f"duplicate key: {k}")
        seen.add(k)

def key(o):
    return tuple(o[k] for k in ("geo", "metric", "period", "scope", "subject", "source"))

def valid_date(s, period=False):
    if not isinstance(s,str):
        return False
    try:
        if period and re.fullmatch(r"\d{4}(-\d{2})?", s):
            dt.date.fromisoformat(s + ("-01-01" if len(s)==4 else "-01"))
        else:
            dt.date.fromisoformat(s)
        return True
    except ValueError:
        return False

def validate(d):
    if d.get("schema_version") != 1:
        raise ValueError("Unsupported schema")
    if not valid_date(d.get("snapshot")):
        raise ValueError("Missing snapshot date")
    geos = d["geographies"]; devices = d["devices"]; obs = d["observations"]
    distinct(geos, lambda x:x["id"]); distinct(devices, lambda x:x["id"]); distinct(obs,key)
    geo_ids = {g["id"] for g in geos}
    if "WORLD" not in geo_ids:
        raise ValueError("WORLD aggregate missing")
    for g in geos:
        if not all(isinstance(g.get(k),str) and g[k].strip() for k in ("id","name","kind")):
            raise ValueError("Invalid geography")
    for p in devices:
        if not all(isinstance(p.get(k),str) and p[k].strip() for k in ("id","name","category","capability")):
            raise ValueError("Invalid device profile")
        w,h=p.get("width"),p.get("height")
        if (w is None)!=(h is None) or (w is not None and not all(type(x) is int and 1<=x<=16384 for x in (w,h))):
            raise ValueError("Invalid dimensions")
    for o in obs:
        if o["geo"] not in geo_ids or o.get("unit") not in UNITS.get(o.get("metric"),set()):
            raise ValueError("Unknown geography or metric/unit mismatch")
        if o.get("status") not in {"observed","estimate"} or not valid_date(o.get("period"),True) or not valid_date(o.get("retrieved")):
            raise ValueError("Invalid provenance/date")
        if not all(isinstance(o.get(k),str) and o[k].strip() for k in ("scope","subject","coverage","source")):
            raise ValueError("Missing source context")
        u=urlparse(o["source"])
        if u.scheme!="https" or not u.hostname or u.username or u.password:
            raise ValueError("Source must be HTTPS without embedded credentials")
        v=o.get("value")
        if type(v) not in (int,float) or not math.isfinite(v) or v<0:
            raise ValueError("Invalid value")
        if o["unit"]=="percent" and v>100:
            raise ValueError("Percent exceeds 100")
        if o["unit"]=="rank" and (v<1 or int(v)!=v):
            raise ValueError("Rank must be a positive integer")
    return {"geographies":len(geos),"devices":len(devices),"observations":len(obs)}

def merge(base,incoming):
    validate(base);validate(incoming)
    out=json.loads(json.dumps(base))
    out["snapshot"]=max(base["snapshot"],incoming["snapshot"])
    for table,k in (("geographies",lambda v:v["id"]),("devices",lambda v:v["id"]),("observations",key)):
        seen={k(v):v for v in out[table]}
        for v in incoming[table]:
            id=k(v)
            if id in seen:
                if seen[id]!=v:
                    raise ValueError(f"Conflicting immutable record: {table} {id}")
            else:
                out[table].append(v);seen[id]=v
    validate(out)
    return out

def rank(data,geo,metric,period,scope,source=None):
    validate(data)
    rows=[o for o in data["observations"] if (o["geo"],o["metric"],o["period"],o["scope"])==(geo,metric,period,scope) and (source is None or o["source"]==source)]
    distinct(rows,lambda o:o["subject"])
    if len({o["unit"] for o in rows})>1 or len({o["source"] for o in rows})>1:
        raise ValueError("Mixed source or unit; select a single comparable source")
    return sorted(rows,key=lambda o:(o["value"] if o["unit"]=="rank" else -o["value"],o["subject"]))

def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="action",required=True)
    v=sub.add_parser("validate");v.add_argument("data")
    v=sub.add_parser("resolve");v.add_argument("command")
    v=sub.add_parser("merge");v.add_argument("base");v.add_argument("incoming");v.add_argument("output")
    v=sub.add_parser("rank");v.add_argument("data");v.add_argument("geo");v.add_argument("metric");v.add_argument("period");v.add_argument("scope");v.add_argument("--source")
    a=p.parse_args()
    read=lambda path:json.loads(pathlib.Path(path).read_text())
    if a.action=="validate": result=validate(read(a.data))
    elif a.action=="resolve":result=resolve(a.command)
    elif a.action=="rank":result=rank(read(a.data),a.geo,a.metric,a.period,a.scope,a.source)
    else:
        out=merge(read(a.base),read(a.incoming))
        path=pathlib.Path(a.output)
        with path.open("x",encoding="utf8") as file:json.dump(out,file,ensure_ascii=False,indent=2);file.write("\n")
        result=validate(out)
    print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
