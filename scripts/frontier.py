#!/usr/bin/env python3
"""Structural discovery gate and append-only identity registry. No network or LLM calls."""
import argparse, copy, hashlib, json, os, re, sys, tempfile
from datetime import date
from depth import validate_depth
from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode
PASSES={"baseline","inversion","long_tail","transfer","exception"}
FITS={"direct","partial","analogue","background"}
STATUSES={"listing","documented","prototype","released","archived","migrated","unavailable","unknown","tested"}
FIELDS=("name","url","mechanism","fit","status","capability","limits","rights")
def load(path):
    with open(path,encoding="utf-8") as f:return json.load(f)
def save(path,data):
    folder=os.path.dirname(os.path.abspath(path)); os.makedirs(folder,exist_ok=True)
    fd,tmp=tempfile.mkstemp(dir=folder,prefix=".frontier-")
    try:
        with os.fdopen(fd,"w",encoding="utf-8") as f:json.dump(data,f,ensure_ascii=False,indent=2);f.write("\n")
        # Publish exclusively: never replace an existing registry, symlink, or file.
        # The temporary file is on the same filesystem and has restrictive permissions.
        os.link(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def norm(value):
    """Ignore only common tracking params; preserve functional query parameters."""
    value=str(value).strip()
    if not value.startswith(("https://","http://")):return value.lower()
    p=urlsplit(value); host=p.netloc.lower(); path=p.path.rstrip("/") or "/"
    q=[(k,v) for k,v in parse_qsl(p.query,keep_blank_values=True) if not(k.lower().startswith("utm_") or k.lower() in {"fbclid","gclid"})]
    if host=="github.com" and len(path.split("/"))==3:path=path.lower()
    return urlunsplit(("https",host,path,urlencode(sorted(q)), ""))
SENSITIVE_QUERY_KEYS = {"access_token","refresh_token","api_key","apikey","auth_token","client_secret","password","authorization","signature","x-amz-signature","x-goog-signature","sig"}
def url_ok(v):
    if not isinstance(v,str):return False
    try:
        p=urlsplit(v)
        return (p.scheme in {"http","https"} and bool(p.hostname)
                and p.username is None and p.password is None
                and not any(k.casefold() in SENSITIVE_QUERY_KEYS for k,_ in parse_qsl(p.query,keep_blank_values=True)))
    except ValueError:return False
def nonempty(v):return isinstance(v,str) and bool(v.strip())
def tokens(f):return {norm(x) for x in [f.get("key",""),f.get("url","")]+f.get("aliases",[]) if nonempty(x)}
def validate(r, strict=True, require_deep=False):
    errors=[]; warnings=[]
    def check(ok,msg):
        if not ok:errors.append(msg)
    check(all(nonempty(r.get(k)) for k in ("run_id","observed_on","problem_id","target")),"missing run identity/target")
    try:date.fromisoformat(r.get("observed_on",""))
    except (ValueError,TypeError):errors.append("invalid observed_on")
    bs=r.get("blockers",[]); ids={b.get("id") for b in bs}
    check(bool(bs) and len(ids)==len(bs) and None not in ids,"missing or duplicate blockers")
    for b in bs:check(all(nonempty(b.get(k)) for k in ("id","stage","layer","description","status")),"incomplete blocker")
    qs=r.get("queries",[]); qset=set(); lanes=set(); trace=set()
    for q in qs:
        query=q.get("query",""); lane=q.get("pass")
        check(nonempty(query),"blank query")
        if nonempty(query):qset.add(query.strip().casefold())
        if lane in PASSES:lanes.add(lane)
        urls=q.get("urls",[]);check(isinstance(urls,list) and all(url_ok(u) for u in urls),"invalid trace URL")
        trace.update(norm(u) for u in urls if url_ok(u))
    budget=r.get("budget",0)
    check(type(budget) is int and budget>0,"invalid budget")
    check(len(qs)<=budget if isinstance(budget,int) else False,"budget exceeded")
    check(len(qset)==len(qs),"duplicate queries")
    if strict:
        partial_deep=(r.get("research_mode")=="deep" and isinstance(r.get("depth"),dict) and r["depth"].get("status")=="partial" and r.get("stop_reason") in {"budget","access","no_results"})
        def coverage(ok,msg):
            if not ok:
                if partial_deep:warnings.append("partial: "+msg)
                else:errors.append(msg)
        coverage(lanes==PASSES,"missing passes: "+",".join(sorted(PASSES-lanes)))
        coverage(len(qset)>=min(10,budget) if isinstance(budget,int) else False,"insufficient queries")
        coverage(nonempty(r.get("exception_question")),"missing exception question")
        coverage(bool(qs) and qs[-1].get("pass")=="exception","exception must close discovery")
    seen=set(); primary=0; relevant=0; mechanisms=set(); domains=set(); per_blocker={b:0 for b in ids}; tested_blockers=set()
    fs=r.get("findings",[])
    for i,f in enumerate(fs):
        pre=f"finding {i+1} ({f.get('name','?')}): "
        check(all(nonempty(f.get(k)) for k in ("name","key","url","mechanism","capability","limits","rights","next_check")),pre+"missing field")
        check(url_ok(f.get("url")),pre+"bad URL")
        alias_values=[f.get("key","")]+f.get("aliases",[])
        check(all(not (isinstance(v,str) and v.strip().lower().startswith(("http://","https://"))) or url_ok(v.strip()) for v in alias_values),pre+"invalid or credential-bearing identity URL")
        check(f.get("fit") in FITS,pre+"bad fit")
        check(f.get("status") in STATUSES,pre+"bad status")
        check(bool(f.get("blockers")) and set(f.get("blockers",[]))<=ids,pre+"unknown blocker")
        ts=tokens(f); check(not bool(ts&seen),pre+"overlapping identity/aliases");seen|=ts
        evs=f.get("evidence",[]);check(bool(evs),pre+"missing evidence")
        p=False
        for e in evs:
            check(url_ok(e.get("url")) and norm(e.get("url","")) in trace,pre+"untraced evidence URL")
            check(e.get("access") in {"opened","snippet","blocked","executed"} and e.get("quality") in {"primary","secondary","weak"} and nonempty(e.get("claim")),pre+"invalid evidence")
            try:date.fromisoformat(e.get("retrieved_on",""))
            except (ValueError,TypeError):errors.append(pre+"invalid evidence date")
            if e.get("access") in {"opened","executed"} and e.get("quality")=="primary":p=True;domains.add(urlsplit(e["url"]).netloc.lower())
        if f.get("status")=="tested":
            verified=any(e.get("access")=="executed" and nonempty(e.get("result")) for e in evs)
            check(verified,pre+"tested without execution result")
            if verified:tested_blockers.update(f.get("blockers",[]))
        changes=f.get("confirmed_changes",[])
        check(isinstance(changes,list),pre+"invalid confirmed_changes")
        fields=set()
        for c in changes:
            field=c.get("field"); old=c.get("previous"); new=c.get("new")
            check(field in FIELDS and field not in fields,pre+"invalid/duplicate confirmed field")
            fields.add(field)
            check(nonempty(old) and nonempty(new) and old!=new and new==f.get(field),pre+"invalid confirmed old/new")
            check(nonempty(c.get("reason")),pre+"missing change reason")
            check(any(e.get("url")==c.get("evidence_url") and e.get("quality")=="primary" and e.get("access") in {"opened","executed"} for e in evs),pre+"change lacks opened primary evidence")
        if not p:warnings.append(pre+"no opened primary evidence")
        if f.get("fit") in {"direct","partial","analogue"}:
            relevant+=1
            if p:
                primary+=1;mechanisms.add(f.get("mechanism","").strip().casefold())
                for bid in f.get("blockers",[]):
                    if bid in per_blocker:per_blocker[bid]+=1
    for b in bs:
        bid=b.get("id")
        if per_blocker.get(bid,0)==0:warnings.append("blocker "+str(bid)+": no relevant opened primary evidence; keep as gap")
        if strict and str(b.get("status","")).lower() in {"resolved","closed"}:
            check(bid in tested_blockers,"blocker "+str(bid)+": resolved without execution evidence")
    check(r.get("stop_reason") in {"budget","access","coverage","no_results"},"invalid stop reason")
    check(isinstance(r.get("gaps"),list) and all(nonempty(x) for x in r.get("gaps",[])),"missing/invalid gaps array")
    de,dw,dm=validate_depth(r,norm,trace,require_deep)
    errors.extend(de);warnings.extend(dw)
    return {"valid":not errors,"errors":errors,"warnings":warnings,"metrics":{"queries":len(qs),"covered_passes":len(lanes),"findings":len(fs),"relevant":relevant,"opened_primary_relevant":primary,"mechanism_labels_primary_relevant":len(mechanisms),"primary_domains":len(domains),"opened_primary_by_blocker":per_blocker,"depth":dm}}
def ident(key):return "SOL-"+hashlib.sha256(norm(key).encode()).hexdigest()[:16].upper()
def import_legacy(old):
    reg={"schema_version":1,"problems":{},"solutions":[],"runs":[],"events":copy.deepcopy(old.get("observed_change_events",[]))}
    for p in old.get("topics",[]):reg["problems"][p["problem_id"]]=copy.deepcopy(p)
    for x in old.get("solutions",[]):
        f={"id":x["solution_id"],"name":x["name"],"key":norm(x["source"]),"url":x["source"],"aliases":x.get("aliases",[]),"blockers":x.get("blockers",[]),"legacy":copy.deepcopy(x),"observations":[],"first_seen_on":old.get("observed_on"),"last_seen_on":old.get("observed_on")}
        reg["solutions"].append(f)
    if old.get("run_id"):reg["runs"].append(old["run_id"])
    return reg
def merge(reg,r):
    if r["run_id"] in reg["runs"]:raise ValueError("run_id already merged")
    reg=copy.deepcopy(reg); sol=reg["solutions"]; events=reg["events"]
    p=reg["problems"].setdefault(r["problem_id"],{"problem_id":r["problem_id"],"blockers":[]})
    p.setdefault("observations",[]).append({"run_id":r["run_id"],"observed_on":r["observed_on"],"target":r["target"],"blockers":copy.deepcopy(r["blockers"]),"gaps":copy.deepcopy(r["gaps"]),"stop_reason":r["stop_reason"]})
    if r.get("research_mode"):p["observations"][-1]["research_mode"]=r["research_mode"]
    if r.get("depth") is not None:p["observations"][-1]["depth"]=copy.deepcopy(r["depth"])
    p["description"]=r["target"]; bmap={b["id"]:b for b in p["blockers"]}; bmap.update({b["id"]:b for b in r["blockers"]});p["blockers"]=list(bmap.values())
    for f in r["findings"]:
        hits=[s for s in sol if tokens(s)&tokens(f)]
        if len(hits)>1:raise ValueError("ambiguous identity: "+f["name"])
        if hits:
            s=hits[0]; before={k:s.get(k) for k in FIELDS}
            aliases=list(dict.fromkeys(s.get("aliases",[])+f.get("aliases",[])+[s["url"],s["key"],f["url"],f["key"]]))
            change_map={c["field"]:c for c in f.get("confirmed_changes",[])}
            enriched={}
            changed={}
            for k in FIELDS:
                incoming=f.get(k)
                if incoming in {None,"","unknown"}:continue
                if k in change_map:
                    c=change_map[k]
                    if before[k]!=c["previous"]:raise ValueError("stale previous value: "+s["id"]+" "+k)
                    s[k]=incoming;changed[k]=copy.deepcopy(c)
                elif before[k] in {None,"","unknown"}:
                    s[k]=incoming;enriched[k]={"old":before[k],"new":incoming}
            s["aliases"]=[x for x in aliases if norm(x) not in {norm(s["url"]),norm(s["key"])}]
            s["blockers"]=sorted(set(s.get("blockers",[]))|set(f["blockers"]))
            for typ,changes in (("ENRICHED",enriched),("UPDATED",changed)):
                if changes:events.append({"run_id":r["run_id"],"solution_id":s["id"],"observed_on":r["observed_on"],"type":typ,"changes":changes,"evidence":copy.deepcopy(f["evidence"])})
        else:
            s={"id":ident(f["key"]),"key":f["key"],"aliases":f.get("aliases",[]),"blockers":f["blockers"],"observations":[],**{k:f[k] for k in FIELDS}}
            if any(x["id"]==s["id"] for x in sol):raise ValueError("identity hash collision")
            sol.append(s)
            events.append({"run_id":r["run_id"],"solution_id":s["id"],"observed_on":r["observed_on"],"type":"NEW","evidence":copy.deepcopy(f["evidence"])})
        s.setdefault("first_seen_on",r["observed_on"])
        s["last_seen_on"]=max(s.get("last_seen_on") or r["observed_on"],r["observed_on"])
        s["observations"].append({"run_id":r["run_id"],"observed_on":r["observed_on"],"finding":copy.deepcopy(f)})
    reg["runs"].append(r["run_id"]);return reg
def main():
    ap=argparse.ArgumentParser();sp=ap.add_subparsers(dest="command",required=True)
    a=sp.add_parser("validate");a.add_argument("run");a.add_argument("--control",action="store_true");a.add_argument("--require-deep",action="store_true")
    a=sp.add_parser("import-legacy");a.add_argument("old");a.add_argument("--out",required=True)
    a=sp.add_parser("merge");a.add_argument("registry");a.add_argument("run");a.add_argument("--out",required=True)
    args=ap.parse_args()
    try:
        if args.command=="validate":
            result=validate(load(args.run),not args.control,args.require_deep);print(json.dumps(result,ensure_ascii=False,indent=2));return 0 if result["valid"] else 1
        if args.command=="import-legacy":save(args.out,import_legacy(load(args.old)));return 0
        r=load(args.run);res=validate(r)
        if not res["valid"]:raise ValueError("; ".join(res["errors"]))
        if os.path.abspath(args.registry)==os.path.abspath(args.out):raise ValueError("write to new path; preserve prior registry")
        save(args.out,merge(load(args.registry),r));return 0
    except (ValueError,KeyError,TypeError,OSError,AttributeError) as e:print(str(e),file=sys.stderr);return 1
if __name__=="__main__":sys.exit(main())
