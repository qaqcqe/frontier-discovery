"""Validate the depth extension; does not prove source truth or actual tool use."""
from collections import Counter
from urllib.parse import urlsplit
KINDS={"claim","implementation","contract","dataset","upstream","constraint","release","issue","test_report","independent_use","counterexample","probe"}
STATES={"supported","partial","refuted","blocked","unresolved"}
ACCESS={"opened","snippet","blocked","executed"}
QUALITY={"primary","secondary","weak"}

def nonempty(x):
    return isinstance(x,str) and bool(x.strip())

def strings(x):
    return isinstance(x,list) and all(nonempty(i) for i in x)

def validate_depth(run, normalize, trace, require=False):
    errors=[]; warnings=[]
    out={"requested":run.get("research_mode")=="deep","status":"not_requested","questions":0,"concrete_questions":0,"answered_questions":0,"drill_rounds":0,"concrete_trail_steps":0,"concrete_by_kind":{},"executed_probes":0,"unresolved_questions":0}
    def check(test,msg):
        if not test:errors.append("depth: "+msg)
    mode=run.get("research_mode")
    if mode is not None:check(mode in {"deep","standard","monitor"},"invalid research_mode")
    if mode!="deep":
        if require or "depth" in run:check(False,"deep mode declaration required")
        return errors,warnings,out
    d=run.get("depth")
    if not isinstance(d,dict):
        check(False,"missing depth object");return errors,warnings,out
    status=d.get("status");out["status"]=status
    check(status in {"complete","partial"},"invalid status")
    complete=status=="complete"
    if status=="partial":
        check(run.get("stop_reason") in {"budget","access","no_results"} and bool(run.get("gaps")),"partial requires budget/access/no_results and explicit gaps")
        warnings.append("depth: partial deep run (not complete)")
    def list_of_dicts(k):
        x=d.get(k)
        if not isinstance(x,list) or not all(isinstance(i,dict) for i in x):
            check(False,"invalid "+k);return []
        return x
    questions=list_of_dicts("questions");rounds=list_of_dicts("rounds");trail=list_of_dicts("trail")
    def index(items,label):
        ids=[i.get("id") for i in items]
        check(all(nonempty(i) for i in ids) and len(set(i for i in ids if isinstance(i,str)))==len(ids),"invalid/duplicate "+label+" IDs")
        return {i["id"]:i for i in items if nonempty(i.get("id"))}
    qm=index(questions,"question");tm=index(trail,"trail");rm=index(rounds,"round")
    bs={b.get("id") for b in run.get("blockers",[])}; out["questions"]=len(qm)
    check(bool(qm),"no questions")
    check({q.get("blocker_id") for q in questions}==bs,"questions must cover all declared blockers")
    concrete=set();seen=set()
    for t in trail:
        tid=t.get("id");pre=f"trail {tid}: "
        url=t.get("url","");kind=t.get("kind");access=t.get("access");quality=t.get("quality")
        check(nonempty(url) and urlsplit(url).scheme in {"http","https"} and normalize(url) in trace,pre+"untraced URL")
        check(kind in KINDS and access in ACCESS and quality in QUALITY,pre+"invalid classification")
        check(nonempty(t.get("locator")) and nonempty(t.get("observation")),pre+"missing locator/observation")
        if "parent" in t:
            check(t.get("parent") in seen,pre+"parent is not an earlier trail step")
        if nonempty(tid):seen.add(tid)
        observed=(access in {"opened","executed"} and quality=="primary" and kind!="claim")
        locator=str(t.get("locator","")).casefold()
        path=urlsplit(url).path.casefold() if isinstance(url,str) else ""
        if observed and ((kind=="implementation" and ("readme" in locator or path.rsplit("/",1)[-1].startswith("readme"))) or (kind=="test_report" and "abstract" in locator)):
            # A README claim/abstract alone is not an inspected implementation or test result.
            observed=False
            warnings.append(pre+"README-only implementation or abstract-only test report; counted as claim, not concrete")
        if access=="executed":
            check(nonempty(t.get("method")) and nonempty(t.get("result")),pre+"execution requires method and result")
            observed=observed and nonempty(t.get("method")) and nonempty(t.get("result"))
        if kind=="probe":check(access=="executed" or (access=="blocked" and nonempty(t.get("observation"))),pre+"probe must be executed or blocked, not a doc claim")
        if observed and nonempty(tid):concrete.add(tid)
    out["concrete_trail_steps"]=len(concrete)
    out["concrete_by_kind"]=dict(Counter(tm[tid]["kind"] for tid in concrete if tid in tm))
    out["executed_probes"]=sum(t.get("kind")=="probe" and t.get("access")=="executed" and nonempty(t.get("method")) and nonempty(t.get("result")) for t in trail)
    def refs(value,available,msg):
        good=strings(value) and len(set(value))==len(value) and set(value)<=set(available)
        check(good,msg)
        return value if good else []
    for q in questions:
        qid=q.get("id");pre=f"question {qid}: "
        check(all(nonempty(q.get(k)) for k in ("question","proof_needed","remaining","next_action")),pre+"missing proof condition/remaining/next action")
        check(q.get("state") in STATES,pre+"invalid state")
        ts=refs(q.get("trail_ids"),tm,pre+"bad trail references")
        has_concrete=bool(set(ts)&concrete)
        if has_concrete:out["concrete_questions"]+=1
        else:warnings.append(pre+"no concrete opened primary artifact")
        if q.get("state") in {"partial","blocked","unresolved"}:out["unresolved_questions"]+=1
        if q.get("state") in {"supported","refuted"}:
            check(has_concrete,pre+"answer requires concrete opened primary artifact")
            if has_concrete:out["answered_questions"]+=1
    if run.get("stop_reason")=="coverage":
        check(all(q.get("state") in {"supported","refuted"} for q in questions),"coverage stop conflicts with unresolved/partial questions; use access/budget/no_results")
    phases=[];qs_used=[];ts_used=[];drilled=set();round_positions={}
    n_queries=len(run.get("queries",[]))
    for pos,r in enumerate(rounds):
        rid=r.get("id");pre=f"round {rid}: ";phase=r.get("phase");phases.append(phase)
        check(phase in {"survey","drill","challenge"},pre+"invalid phase")
        check(nonempty(r.get("trigger")) and nonempty(r.get("outcome")),pre+"missing trigger/outcome")
        ids=refs(r.get("questions"),qm,pre+"bad question references")
        check(bool(ids),pre+"no question")
        if phase=="drill":drilled.update(ids);out["drill_rounds"]+=1
        if phase in {"drill","challenge"}:
            # Require an actual earlier round identifier to operationalize adaptive pivots.
            prior=r.get("trigger_from")
            check(nonempty(prior) and prior in round_positions,pre+"missing earlier trigger_from round")
        if nonempty(rid):round_positions[rid]=pos
        qi=r.get("query_indices")
        check(isinstance(qi,list) and all(type(i) is int and 1<=i<=n_queries for i in qi),pre+"invalid query indices")
        if not isinstance(qi,list) or not all(type(i) is int and 1<=i<=n_queries for i in qi):qi=[]
        ti=refs(r.get("trail_ids"),tm,pre+"bad trail references")
        check(bool(qi or ti),pre+"no actual query or inspection")
        qs_used.extend(qi);ts_used.extend(ti)
    check(qs_used==list(range(1,n_queries+1)),"queries must be assigned once, in actual order")
    check(Counter(ts_used)==Counter(tm.keys()),"each trail step must belong to exactly one round")
    owned={tid:i for i,r in enumerate(rounds) for tid in (r.get("trail_ids") or []) if isinstance(tid,str)}
    for tid,t in tm.items():
        if t.get("parent") in owned and tid in owned:check(owned[t.get("parent")]<=owned[tid],f"trail {tid}: inspected before its parent round")
    if complete:
        check(bool(phases) and phases[0]=="survey" and phases[-1]=="challenge","complete must start survey and end challenge")
        check(out["drill_rounds"]>=2,"complete needs at least two adaptive drill rounds")
        check(set(qm)<=drilled,"every question must be addressed by a drill round")
        check(not any(p=="survey" for p in phases[1:]),"survey must precede drill/challenge")
        # Challenge can open a new drill branch, but first challenge must follow at least two drills.
        if "challenge" in phases:check(phases[:phases.index("challenge")].count("drill")>=2,"first challenge must follow two drills")
        check(bool(trail) or run.get("stop_reason")=="no_results","complete requires inspection trail or disclosed no results")
    review=d.get("review")
    if not isinstance(review,dict):
        check(False,"missing review")
    else:
        check(review.get("mode") in {"self","independent","unavailable"},"invalid review mode")
        if review.get("mode")=="independent":check(nonempty(review.get("reviewer_ref")),"independent review requires actual reviewer reference")
        checks=review.get("checks")
        check(isinstance(checks,list) and all(isinstance(c,dict) for c in checks),"invalid review checks")
        if isinstance(checks,list) and all(isinstance(c,dict) for c in checks):
            checked=0
            for c in checks:
                check(nonempty(c.get("question")) and nonempty(c.get("result")) and c.get("disposition") in {"checked","blocked","open"},"invalid review check")
                ts=refs(c.get("trail_ids"),tm,"review check has invalid trail references")
                if c.get("disposition")=="checked":
                    # A negative search with no opened result may be blocked or open, not proof.
                    check(bool(ts),"review checked without trace evidence")
                    checked+=bool(ts)
            if complete:check(bool(checks) and (checked or run.get("stop_reason") in {"access","no_results","budget"}),"complete coverage requires challenge evidence")
        if complete and review.get("mode")=="unavailable":check(run.get("stop_reason") in {"access","budget","no_results"},"complete coverage cannot skip review")
    return errors,warnings,out
