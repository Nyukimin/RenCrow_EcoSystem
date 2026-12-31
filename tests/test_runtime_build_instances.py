import copy
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import validate_ecosystem as validator
import check_runtime_builds as runtime
import register_build as adoption
import check_deployed_binaries as deployed
from test_check_runtime_builds import FakeIdentityAPI


class RuntimeBuildInstancesTest(unittest.TestCase):
    def setUp(self):
        self.manifest = json.loads((ROOT / "ecosystem.yaml").read_text())
        self.component = self.manifest["components"]["board"]
        self.package = "github.com/Nyukimin/RenCrow_BOARD"
        binaries = self.component["deployment"]["go_binaries"]
        old = next(x for x in binaries if x["main_package"] == self.package)
        index = binaries.index(old)
        self.a, self.b = copy.deepcopy(old), copy.deepcopy(old)
        for slot, name, port, revision in [(self.a,"canonical",19301,"a"*40),(self.b,"studio",19302,"b"*40)]:
            slot.update(deployment_instance=name, observed_path="%h/.fixture/"+name, version=revision,
                        runtime_identity={"kind":"http_json","url":f"http://127.0.0.1:{port}/health","build_path":"build"})
            slot.pop("installed_path",None)
            c=copy.deepcopy(next(iter(old["adopted_builds"].values()))["candidate"])
            c.update(source_revision=revision,build_id="fixture-"+name,goos="darwin",goarch="arm64")
            slot["adopted_builds"]={"darwin-arm64":{"candidate":c,"adopted_at":"2026-12-01T10:00:00Z","acceptance_ref":"synthetic"}}
        binaries[:] = [item for item in binaries if item["main_package"] != self.package]
        binaries[index:index] = [self.a,self.b]

    def test_exact_separate_and_mutants(self):
        validator.validate_manifest(self.manifest)
        for change in ["missing","duplicate","samepath","sameurl","nohttp","managed_other"]:
            with self.subTest(change=change):
                bad=copy.deepcopy(self.manifest)
                a,b=[x for x in bad["components"]["board"]["deployment"]["go_binaries"] if x["main_package"]==self.package]
                if change=="missing": b.pop("deployment_instance")
                elif change=="duplicate": b["deployment_instance"]=a["deployment_instance"]
                elif change=="samepath": b["observed_path"]=a["observed_path"]
                elif change=="sameurl": b["runtime_identity"]=a["runtime_identity"]
                elif change=="nohttp": b["runtime_identity"]={"kind":"cli"}
                elif change=="managed_other": b["installed_path"]="%h/.fixture/wrong"
                with self.assertRaises(validator.ManifestError): validator.validate_manifest(bad)

    def test_runtime_exact_selection_and_comparison(self):
        def fetch(url,opts):
            s=self.a if url==self.a["runtime_identity"]["url"] else self.b
            candidate=s["adopted_builds"]["darwin-arm64"]["candidate"]
            identity={key:candidate[key] for key in ("schema_version","module","main_package","source_revision","source_modified","build_id","built_at","goos","goarch")}
            identity.update(instance_id="ephemeral",started_at="2026-12-01T10:01:00Z")
            return 200,{"build":identity},None
        with self.assertRaises(validator.ManifestError):
            runtime.check_manifest(self.manifest,FakeIdentityAPI,"board",fetcher=fetch,main_package_filter=self.package)
        for s in [self.a,self.b]:
            rows=runtime.check_manifest(self.manifest,FakeIdentityAPI,"board",fetcher=fetch,main_package_filter=self.package,deployment_instance_filter=s["deployment_instance"])
            self.assertEqual(len(rows),1)
            self.assertEqual(rows[0]["deployment_instance"],s["deployment_instance"])
            self.assertEqual(rows[0]["status"],"MATCH")

    def test_adoption_requires_exact_selector_and_preserves_other(self):
        original=copy.deepcopy(self.b)
        with tempfile.TemporaryDirectory() as d:
            m=Path(d)/"manifest"; c=Path(d)/"candidate"
            m.write_text(json.dumps(self.manifest))
            candidate=copy.deepcopy(self.a["adopted_builds"]["darwin-arm64"]["candidate"])
            candidate.update(source_revision="c"*40,build_id="fixture-new-canonical")
            c.write_text(json.dumps(candidate))
            kw=dict(manifest_path=m,candidate_path=c,expected_catalog_sha256=hashlib.sha256(m.read_bytes()).hexdigest(),adopted_at="2026-12-02T10:00:00Z",acceptance_ref="synthetic",apply=True)
            with self.assertRaises(adoption.AdoptionError): adoption.register_build(**kw)
            result=adoption.register_build(**kw,deployment_instance="canonical")
            self.assertEqual(result["deployment_instance"],"canonical")
            saved=json.loads(m.read_text())
            a,b=[x for x in saved["components"]["board"]["deployment"]["go_binaries"] if x["main_package"]==self.package]
            self.assertEqual(a["version"],"c"*40)
            self.assertEqual(b,original)
            kw["expected_catalog_sha256"]=hashlib.sha256(m.read_bytes()).hexdigest()
            with self.assertRaises(adoption.AdoptionError): adoption.register_build(**kw,deployment_instance="studio")

    def test_deployed_observed_path_never_grants_managed_authority(self):
        args=(self.component,self.package,self.package)
        workspace=Path("/fixture")
        for s in [self.a,self.b]:
            path=Path.home()/s["observed_path"][3:]
            self.assertEqual(deployed.go_binary_pin(*args,binary_path=str(path),workspace=workspace),s["version"])
            self.assertFalse(deployed.has_managed_install_path(*args,binary_path=str(path),workspace=workspace))
        self.assertEqual(deployed.go_binary_pin(*args,binary_path="/unknown",workspace=workspace),"")
        self.assertFalse(deployed.has_managed_install_path(*args,binary_path="/unknown",workspace=workspace))


    def test_inventory_unknown_path_is_red_and_never_redeployable(self):
        with tempfile.TemporaryDirectory() as d:
            workspace = Path(d)
            known = workspace / "known"
            unknown = workspace / "unknown"
            for path in [known, unknown]:
                path.write_bytes(b"fixture")
            self.a["observed_path"] = "%workspace%/known"
            self.b["observed_path"] = "%workspace%/other"
            manifest = workspace / "manifest"
            partial = {"components": {"board":self.component}}
            manifest.write_text(json.dumps(partial))
            adapter = mock.Mock()
            adapter.services.return_value = ["fixture.known","fixture.unknown"]
            adapter.contract_unit.side_effect = lambda unit: unit
            adapter.exec_path.side_effect = lambda unit: str(known if unit == "fixture.known" else unknown)
            info = {"module":self.package,"main_package":self.package,"revision":self.a["version"],"modified":False}
            with mock.patch.object(deployed, "build_info", return_value=info):
                rows = deployed.collect(manifest,workspace,"fixture",adapter)
            by_path = {row["binary"]:row for row in rows}
            self.assertEqual(by_path[str(known)]["status"],deployed.MATCH)
            self.assertEqual(by_path[str(unknown)]["status"],deployed.MISMATCH)
            self.assertFalse(by_path[str(unknown)]["managed_path_declared"])
            self.assertFalse(by_path[str(known)]["managed_path_declared"])
