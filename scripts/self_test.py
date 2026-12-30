"""Deterministic tests for registry and contract. Fixtures do not measure discovery quality."""
import copy, unittest, tempfile
from pathlib import Path
import frontier as f
def finding(key="github:a/one",url="https://github.com/a/one",name="One"):
    return {"name":name,"key":key,"url":url,"aliases":[],"blockers":["B"],"mechanism":"mechanism","fit":"partial","status":"documented","capability":"maintainer claim","limits":"not verified","rights":"unknown","next_check":"inspect license","evidence":[{"url":url,"access":"opened","quality":"primary","claim":"a published statement","retrieved_on":"2026-12-29"}]}
def run(findings=None,run_id="R1"):
    fs=findings if findings is not None else [finding()]
    passes=["baseline","inversion","long_tail","transfer","exception"]
    qs=[{"pass":p,"query":p+str(i),"urls":[x["url"] for x in fs]} for p in passes for i in range(2)]
    return {"run_id":run_id,"observed_on":"2026-12-29","problem_id":"P","target":"capability","blockers":[{"id":"B","stage":"feasibility","layer":"OS","description":"gap","status":"open"}],"budget":10,"queries":qs,"findings":fs,"gaps":["unknown"],"stop_reason":"coverage","exception_question":"Where did current map fail?"}
def empty():return {"schema_version":1,"problems":{},"solutions":[],"runs":[],"events":[]}
def deep_run():
    r=run()
    u=r["findings"][0]["url"]
    r["research_mode"]="deep"
    r["depth"]={"status":"complete",
        "questions":[{"id":"Q","blocker_id":"B","question":"Which artifact proves it?","proof_needed":"actual contract","state":"supported","trail_ids":["T2"],"remaining":"none in scope","next_action":"record"}],
        "trail":[{"id":"T1","url":u,"kind":"claim","access":"opened","quality":"primary","locator":"README","observation":"claim"},
                 {"id":"T2","parent":"T1","url":u,"kind":"contract","access":"opened","quality":"primary","locator":"contract section","observation":"specific schema"},
                 {"id":"T3","parent":"T2","url":u,"kind":"implementation","access":"opened","quality":"primary","locator":"src/main.py::handler","observation":"implementation inspected"},
                 {"id":"T4","parent":"T3","url":u,"kind":"constraint","access":"opened","quality":"primary","locator":"supported versions","observation":"scope restriction"}],
        "rounds":[
            {"id":"R1","phase":"survey","questions":["Q"],"query_indices":[1,2,3],"trail_ids":["T1"],"trigger":"initial","outcome":"claim"},
            {"id":"R2","phase":"drill","questions":["Q"],"query_indices":[4,5],"trail_ids":["T2"],"trigger_from":"R1","trigger":"claim unproven","outcome":"contract"},
            {"id":"R3","phase":"drill","questions":["Q"],"query_indices":[6,7,8],"trail_ids":["T3"],"trigger_from":"R2","trigger":"contract needs implementation","outcome":"code"},
            {"id":"R4","phase":"challenge","questions":["Q"],"query_indices":[9,10],"trail_ids":["T4"],"trigger_from":"R3","trigger":"code version scope","outcome":"limitations"}],
        "review":{"mode":"self","checks":[{"question":"Compatible versions?","disposition":"checked","trail_ids":["T4"],"result":"limited"}]}}
    return r

class DepthTests(unittest.TestCase):
    def test_complete_deep_valid(self):
        v=f.validate(deep_run(),require_deep=True)
        self.assertTrue(v["valid"],v);self.assertEqual(v["metrics"]["depth"]["answered_questions"],1)
    def test_deep_flag_rejects_legacy_declaration(self):
        self.assertFalse(f.validate(run(),require_deep=True)["valid"])
    def test_missing_depth_rejected(self):
        r=run();r["research_mode"]="deep";self.assertFalse(f.validate(r)["valid"])
    def test_missing_round_rejected(self):
        r=deep_run();r["depth"]["rounds"].pop(2);self.assertFalse(f.validate(r)["valid"])
    def test_fake_adaptive_trigger_rejected(self):
        r=deep_run();r["depth"]["rounds"][1]["trigger_from"]="R4";self.assertFalse(f.validate(r)["valid"])
    def test_duplicate_query_assignment_rejected(self):
        r=deep_run();r["depth"]["rounds"][1]["query_indices"].append(3);self.assertFalse(f.validate(r)["valid"])
    def test_untraced_artifact_rejected(self):
        r=deep_run();r["depth"]["trail"][1]["url"]="https://other.example/no";self.assertFalse(f.validate(r)["valid"])
    def test_future_parent_rejected(self):
        r=deep_run();r["depth"]["trail"][1]["parent"]="T4";self.assertFalse(f.validate(r)["valid"])
    def test_claim_only_not_supported(self):
        r=deep_run();r["depth"]["questions"][0]["trail_ids"]=["T1"];self.assertFalse(f.validate(r)["valid"])
    def test_readme_not_implementation_proof(self):
        r=deep_run();r["depth"]["trail"][1].update(kind="implementation",locator="README Api Used")
        self.assertFalse(f.validate(r,require_deep=True)["valid"])
    def test_abstract_not_test_report_proof(self):
        r=deep_run();r["depth"]["trail"][1].update(kind="test_report",locator="Abstract")
        self.assertFalse(f.validate(r,require_deep=True)["valid"])
    def test_snippet_not_supported(self):
        r=deep_run();r["depth"]["trail"][1]["access"]="snippet";self.assertFalse(f.validate(r)["valid"])
    def test_unresolved_coverage_rejected(self):
        r=deep_run();r["depth"]["questions"][0]["state"]="partial";self.assertFalse(f.validate(r)["valid"])
    def test_partial_run_honest(self):
        r=deep_run();r["depth"]["status"]="partial";r["stop_reason"]="budget";r["depth"]["questions"][0]["state"]="unresolved"
        v=f.validate(r,require_deep=True);self.assertTrue(v["valid"],v);self.assertIn("partial deep run"," ".join(v["warnings"]))
    def test_genuine_early_access_partial_valid(self):
        r=deep_run();r["stop_reason"]="access";r["gaps"]=["public retrieval unavailable"];r["queries"]=r["queries"][:3]
        d=r["depth"];d["status"]="partial";d["trail"]=d["trail"][:1];d["rounds"]=d["rounds"][:1]
        d["questions"][0].update(state="blocked",trail_ids=["T1"],remaining="No deeper artifact access",next_action="Seek authorized source")
        d["review"]={"mode":"unavailable","checks":[]}
        v=f.validate(r,require_deep=True);self.assertTrue(v["valid"],v);self.assertIn("missing passes"," ".join(v["warnings"]))
    def test_partial_cannot_claim_coverage(self):
        r=deep_run();r["depth"]["status"]="partial";self.assertFalse(f.validate(r)["valid"])
    def test_executed_probe_requires_result_and_method(self):
        r=deep_run();r["depth"]["trail"][1].update(kind="probe",access="executed");self.assertFalse(f.validate(r)["valid"])
        r["depth"]["trail"][1].update(method="documented GET, synthetic fixture",result="observed sample");self.assertTrue(f.validate(r)["valid"])
    def test_review_checked_requires_evidence(self):
        r=deep_run();r["depth"]["review"]["checks"][0]["trail_ids"]=[];self.assertFalse(f.validate(r)["valid"])
    def test_independent_review_requires_reference(self):
        r=deep_run();r["depth"]["review"]["mode"]="independent";self.assertFalse(f.validate(r)["valid"])
    def test_depth_history_preserved_with_same_identity(self):
        original=f.merge(empty(),run())
        r=deep_run();r["run_id"]="R2";r["findings"][0]["capability"]="new phrasing"
        merged=f.merge(original,r)
        self.assertEqual(merged["solutions"][0]["id"],original["solutions"][0]["id"])
        self.assertEqual(merged["events"],original["events"])
        obs=merged["problems"]["P"]["observations"][-1]
        self.assertEqual(obs["depth"],r["depth"])
    def test_question_coverage_all_blockers(self):
        r=deep_run();r["blockers"].append({"id":"B2","stage":"testing","layer":"data","description":"gap","status":"open"})
        self.assertFalse(f.validate(r)["valid"])

class FrontierTests(unittest.TestCase):
    def test_valid(self):self.assertTrue(f.validate(run())["valid"])
    def test_missing_passes(self):
        r=run();r["queries"]=r["queries"][:2];self.assertFalse(f.validate(r)["valid"])
    def test_duplicate_query(self):
        r=run();r["queries"][1]["query"]=r["queries"][0]["query"];self.assertFalse(f.validate(r)["valid"])
    def test_untraced_evidence(self):
        r=run();r["findings"][0]["evidence"][0]["url"]="https://other.example/a";self.assertFalse(f.validate(r)["valid"])
    def test_falsely_tested(self):
        r=run();r["findings"][0]["status"]="tested";self.assertFalse(f.validate(r)["valid"])
    def test_link_duplicate(self):
        r=run([finding(),finding("github:a/two","https://github.com/A/ONE/?utm_source=x","Two")]);self.assertFalse(f.validate(r)["valid"])
    def test_unknown_blocker(self):
        r=run();r["findings"][0]["blockers"]=["unknown"];self.assertFalse(f.validate(r)["valid"])
    def test_budget(self):
        r=run();r["budget"]=9;self.assertFalse(f.validate(r)["valid"])
    def test_does_not_count_snippet_as_primary(self):
        r=run();r["findings"][0]["evidence"][0]["access"]="snippet";self.assertEqual(f.validate(r)["metrics"]["opened_primary_relevant"],0)
    def test_uncovered_blocker_warning(self):
        r=run();r["blockers"].append({"id":"B2","stage":"testing","layer":"data","description":"uncovered","status":"open"})
        out=f.validate(r)
        self.assertTrue(out["valid"]);self.assertEqual(out["metrics"]["opened_primary_by_blocker"]["B2"],0);self.assertTrue(out["warnings"])
    def test_no_unsupported_resolution(self):
        r=run();r["blockers"][0]["status"]="resolved"
        self.assertFalse(f.validate(r)["valid"])
    def test_duplicate_run(self):
        r=run();reg=f.merge(empty(),r)
        with self.assertRaises(ValueError):f.merge(reg,r)
    def test_migration_keeps_id_and_new_key(self):
        reg=f.merge(empty(),run()); sid=reg["solutions"][0]["id"]
        changed=finding("github:b/one","https://github.com/b/one","One Next")
        changed["aliases"]=["https://github.com/a/one"];changed["status"]="migrated"
        changed["rights"]="MIT"
        changed["confirmed_changes"]=[{"field":"status","previous":"documented","new":"migrated","reason":"announced relocation","evidence_url":changed["url"]},{"field":"url","previous":"https://github.com/a/one","new":changed["url"],"reason":"announced relocation","evidence_url":changed["url"]}]
        self.assertTrue(f.validate(run([changed],"R2"))["valid"])
        merged=f.merge(reg,run([changed],"R2"))
        self.assertEqual(len(merged["solutions"]),1)
        self.assertEqual(merged["solutions"][0]["id"],sid)
        self.assertIn("github:b/one",f.tokens(merged["solutions"][0]))
        self.assertEqual(merged["events"][-1]["type"],"UPDATED")
        self.assertEqual(len(merged["solutions"][0]["observations"]),2)
    def test_paraphrase_not_change(self):
        reg=f.merge(empty(),run())
        a=finding();a["capability"]="equivalent wording"
        merged=f.merge(reg,run([a],"R2"))
        self.assertEqual(merged["events"],reg["events"])
        self.assertEqual(merged["solutions"][0]["capability"],"maintainer claim")
        self.assertEqual(len(merged["solutions"][0]["observations"]),2)
    def test_enrichment_not_world_change(self):
        reg=f.merge(empty(),run())
        a=finding();a["rights"]="MIT"
        merged=f.merge(reg,run([a],"R2"))
        self.assertEqual(merged["events"][-1]["type"],"ENRICHED")
    def test_no_false_change_without_primary(self):
        a=finding();a["status"]="released"
        a["confirmed_changes"]=[{"field":"status","previous":"prototype","new":"released","reason":"said release","evidence_url":a["url"]}]
        a["evidence"][0]["access"]="snippet"
        self.assertFalse(f.validate(run([a]))["valid"])
    def test_stale_change_rejected(self):
        reg=f.merge(empty(),run());a=finding();a["status"]="released"
        a["confirmed_changes"]=[{"field":"status","previous":"prototype","new":"released","reason":"release","evidence_url":a["url"]}]
        with self.assertRaises(ValueError):f.merge(reg,run([a],"R2"))
    def test_last_seen_only_when_observed(self):
        reg=f.merge(empty(),run());r=run([], "R2");r["observed_on"]="2027-01-05"
        merged=f.merge(reg,r)
        self.assertEqual(merged["solutions"][0]["last_seen_on"],"2026-12-29")
        self.assertEqual(len(merged["problems"]["P"]["observations"]),2)
    def test_no_silent_deletion(self):
        reg=f.merge(empty(),run()); merged=f.merge(reg,run([],"R2"))
        self.assertEqual(len(merged["solutions"]),1)
        self.assertEqual(len(merged["events"]),1)
    def test_unknown_not_overwrite(self):
        a=finding();a["rights"]="MIT";reg=f.merge(empty(),run([a]))
        merged=f.merge(reg,run([finding()],"R2"))
        self.assertEqual(merged["solutions"][0]["rights"],"MIT")
    def test_legacy_id(self):
        a={"topics":[{"problem_id":"P","blockers":[]}],"solutions":[{"solution_id":"SOL-LEGACY","name":"One","source":"https://github.com/a/one","blockers":["B"]}]}
        reg=f.merge(f.import_legacy(a),run());self.assertEqual(reg["solutions"][0]["id"],"SOL-LEGACY")
    def test_ambiguous_migration(self):
        reg=f.merge(empty(),run([finding(),finding("github:a/two","https://github.com/a/two","Two")]))
        a=finding("github:b/one","https://github.com/b/one");a["aliases"]=["https://github.com/a/one","https://github.com/a/two"]
        with self.assertRaises(ValueError):f.merge(reg,run([a],"R2"))
    def test_query_semantic_parameters_preserved(self):
        self.assertNotEqual(f.norm("https://example.org/db?id=1"),f.norm("https://example.org/db?id=2"))
    def test_no_factual_proof_from_schema(self):
        r=run();r["findings"][0]["evidence"][0]["access"]="snippet";self.assertTrue(f.validate(r)["valid"]);self.assertTrue(f.validate(r)["warnings"])
class SecurityTests(unittest.TestCase):
    def test_new_output_only(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"registry.json"
            f.save(path,{"run":"first"})
            before=path.read_bytes()
            with self.assertRaises(FileExistsError):f.save(path,{"run":"second"})
            self.assertEqual(path.read_bytes(),before)
            self.assertEqual(list(Path(folder).iterdir()),[path])
    def test_existing_symlink_not_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            target=Path(folder)/"original.json";target.write_text("original")
            path=Path(folder)/"alias.json";path.symlink_to(target)
            with self.assertRaises(FileExistsError):f.save(path,{"run":"new"})
            self.assertTrue(path.is_symlink());self.assertEqual(target.read_text(),"original")
    def test_credential_bearing_urls_rejected(self):
        for url in ("https://user@example.org/data","https://example.org/data?access_token=example-value","https://example.org/data?X-Amz-Signature=example-value"):
            with self.subTest(url=url):self.assertFalse(f.validate(run([finding(url=url)]))["valid"])
    def test_credential_bearing_alias_rejected(self):
        a=finding();a["aliases"]=["https://example.org/data?api_key=example-value"]
        self.assertFalse(f.validate(run([a]))["valid"])
    def test_public_ordinary_query_allowed(self):
        self.assertTrue(f.url_ok("https://example.org/data?id=one&lang=en"))
if __name__=="__main__":unittest.main(verbosity=2)
