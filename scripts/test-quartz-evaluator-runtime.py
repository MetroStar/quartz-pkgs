import hashlib
from datetime import datetime, timezone
import importlib.util
import io
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tarfile
import tempfile
import unittest
from unittest.mock import patch


SCRIPTS = Path("/app/scripts/shell")


class EvaluatorRuntimeTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.target = self.root / "source"
        self.target.mkdir()
        (self.target / "README").write_text("Controlled OCI runtime fixture\n")
        subprocess.run(["git", "init", "--initial-branch=main", str(self.target)], check=True, capture_output=True)
        subprocess.run(["git", "-C", str(self.target), "add", "README"], check=True, capture_output=True)
        subprocess.run([
            "git", "-C", str(self.target), "-c", "user.name=Quartz Runtime Test",
            "-c", "user.email=runtime@example.invalid", "-c", "commit.gpgsign=false",
            "commit", "-m", "Create controlled runtime fixture",
        ], check=True, capture_output=True)
        self.revision = subprocess.check_output(
            ["git", "-C", str(self.target), "rev-parse", "HEAD"], text=True,
        ).strip()

    def archive(self, revision, corrupt=False):
        stream = io.BytesIO()
        with tarfile.open(fileobj=stream, mode="w") as layer:
            body = b"Controlled runtime fixture\n"
            member = tarfile.TarInfo("app/marker.txt")
            member.size = len(body)
            layer.addfile(member, io.BytesIO(body))
        layer_bytes = stream.getvalue()
        members = {}

        def blob(body, media_type):
            digest = hashlib.sha256(body).hexdigest()
            members["blobs/sha256/" + digest] = body
            return {"digest": "sha256:" + digest, "size": len(body), "mediaType": media_type}

        config = blob(json.dumps({
            "architecture": "arm64" if platform.machine() == "aarch64" else "amd64",
            "os": "linux",
            "config": {"Labels": {"org.opencontainers.image.revision": revision}},
            "rootfs": {"type": "layers", "diff_ids": ["sha256:" + hashlib.sha256(layer_bytes).hexdigest()]},
        }).encode(), "application/vnd.oci.image.config.v1+json")
        layer = blob(layer_bytes, "application/vnd.oci.image.layer.v1.tar")
        manifest = blob(json.dumps({
            "schemaVersion": 2, "mediaType": "application/vnd.oci.image.manifest.v1+json",
            "config": config, "layers": [layer],
        }).encode(), "application/vnd.oci.image.manifest.v1+json")
        members["index.json"] = json.dumps({
            "schemaVersion": 2, "mediaType": "application/vnd.oci.image.index.v1+json",
            "manifests": [manifest],
        }).encode()
        members["oci-layout"] = b'{"imageLayoutVersion":"1.0.0"}'
        if corrupt:
            members["blobs/sha256/" + layer["digest"].split(":")[1]] = b"tampered"
        archive = self.root / "image.tar"
        with tarfile.open(archive, mode="w") as output:
            for name, body in members.items():
                member = tarfile.TarInfo(name)
                member.size = len(body)
                output.addfile(member, io.BytesIO(body))
        return archive

    def run_import(self, archive):
        return subprocess.run([
            sys.executable, str(SCRIPTS / "import-build-archive.py"),
            str(archive), str(self.target), str(self.root / "build"),
        ], capture_output=True, text=True, timeout=30)

    def test_native_toolchain_executes(self):
        for command in (
            ["git", "--version"], ["node", "--version"], ["java", "-version"],
            ["trivy", "--version"], ["grype", "version"], ["syft", "version"],
            ["clamscan", "--version"], ["nmap", "--version"],
        ):
            with self.subTest(command=command):
                result = subprocess.run(command, capture_output=True, text=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_optional_enrichment_skip_is_explicit_and_preserves_findings(self):
        source = (SCRIPTS / "run-target-security-scan.sh").read_text()
        start = 'if [[ "${EPYON_SKIP_ENRICHMENT:-false}" == "true" ]]; then'
        blocks = source.split(start)[1:]
        self.assertEqual(len(blocks), 2)
        harness = "\n".join(start + block.split("\nfi", 1)[0] + "\nfi" for block in blocks)
        tools = self.root / "enrichment-tools"
        tools.mkdir()
        for script in ("enrich-findings.sh", "enrich-findings-multi-feed.sh"):
            path = tools / script
            path.write_text('#!/bin/sh\nprintf "%s\\n" "$0" >> "$SCAN_DIR/calls"\n')
            path.chmod(0o755)
            # The hardened runtime mounts /tmp noexec, so run stubs through sh.
            invocation = f'"$SCRIPT_DIR/{script}" --scan-dir'
            self.assertEqual(harness.count(invocation), 1)
            harness = harness.replace(invocation, "sh " + invocation)
        for setting in (None, "false", "true"):
            scan = self.root / f"enrichment-{setting}"
            scan.mkdir()
            findings = scan / "security-findings-summary.json"
            original = '{"findings":[{"severity":"critical","id":"fixture"}]}'
            findings.write_text(original)
            environment = dict(os.environ, SCAN_DIR=str(scan), SCRIPT_DIR=str(tools), YELLOW="", NC="")
            environment.pop("EPYON_SKIP_ENRICHMENT", None)
            if setting is not None:
                environment["EPYON_SKIP_ENRICHMENT"] = setting
            result = subprocess.run(["bash", "-eu", "-c", harness], env=environment,
                                    capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(findings.read_text(), original)
            if setting == "true":
                self.assertFalse((scan / "calls").exists())
                for name in ("nvd-enrichment-status.json", "multi-feed-enrichment-status.json"):
                    report = json.loads((scan / name).read_text())
                    self.assertEqual(report["status"], "skipped")
                    self.assertIn("EPYON_SKIP_ENRICHMENT=true", report["reason"])
            else:
                self.assertEqual(len((scan / "calls").read_text().splitlines()), 2)
                self.assertFalse((scan / "nvd-enrichment-status.json").exists())

    def test_secret_values_stay_out_of_logs_and_reports(self):
        token = "squ_" + "Ab1Cd2Ef3Gh4" * 3
        sonar = (SCRIPTS / "run-sonar-analysis.sh").read_text()
        self.assertNotIn("SONAR_TOKEN:0:", sonar)
        display = [line for line in sonar.splitlines() if line.startswith("TOKEN_DISPLAY=")]
        self.assertEqual(len(display), 1)
        result = subprocess.run(["bash", "-euc", display[0] + '\nprintf "%s" "$TOKEN_DISPLAY"'],
                                env=dict(os.environ, SONAR_TOKEN=token), capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, f"[set, {len(token)} chars]")
        self.assertNotRegex((SCRIPTS / "generate-scan-findings-summary.sh").read_text(), r"\.Raw\b|raw_secret")
        self.assertEqual((SCRIPTS / "generate-scan-findings-summary.sh").read_text().count("redacted_secret: .Redacted,"), 2)

        source = (SCRIPTS / "run-trufflehog-scan.sh").read_text()
        start = "    # Quartz: remove raw secret values"
        self.assertEqual(source.count(start), 1)
        snippet = start + source.split(start, 1)[1].split('\n    if [ -f "$output_file" ]; then', 1)[0]
        harness = "redact() {\n" + snippet + "\n}\nredact"
        finding = {
            "DetectorName": "SonarQube", "Verified": False, "Raw": token, "RawV2": token + "-v2",
            "Redacted": "squ_****", "ExtraData": {"nested": {"Raw": token, "kept": True}},
            "SourceMetadata": {"Data": {"Filesystem": {"file": "/workspace/app.env", "line": 3}}},
        }
        cases = {
            "findings": ("\n".join(json.dumps(dict(finding, Verified=bool(i))) for i in range(2)) + "\n", 0),
            "no-tool": ("[]\n", 0),
            "no-findings": ("", 0),
            "truncated": (json.dumps(finding)[:-20], 1),
        }
        for name, (body, status) in cases.items():
            with self.subTest(case=name):
                output = self.root / f"trufflehog-{name}.json"
                output.write_text(body)
                log = self.root / f"trufflehog-{name}.log"
                result = subprocess.run(
                    ["bash", "-c", harness], capture_output=True, text=True, timeout=10,
                    env=dict(os.environ, output_file=str(output), SCAN_LOG=str(log), scan_type="filesystem"),
                )
                self.assertEqual(result.returncode, status, result.stderr)
                self.assertFalse(Path(str(output) + ".redacted").exists())
                if status:
                    self.assertFalse(output.exists())
                    self.assertIn("could not be redacted", result.stderr)
                    continue
                redacted = output.read_text()
                self.assertNotIn(token, redacted)
                if name == "findings":
                    rows = [json.loads(line) for line in redacted.splitlines()]
                    self.assertEqual([row["Verified"] for row in rows], [False, True])
                    for row in rows:
                        self.assertEqual(row["Redacted"], "squ_****")
                        self.assertEqual(row["ExtraData"], {"nested": {"kept": True}})
                        self.assertEqual(row["SourceMetadata"], finding["SourceMetadata"])
                        self.assertNotIn("Raw", row)
                        self.assertNotIn("RawV2", row)
                    self.assertEqual(redacted.count('"DetectorName"'), 2)
                else:
                    self.assertEqual(redacted, body)

    def test_native_api_discovery_preserves_numeric_counts(self):
        cases = {
            "python-openapi": ({
                "openapi.json": json.dumps({
                    "openapi": "3.1.0", "info": {"title": "Example API", "version": "0.1.0"}, "paths": {},
                }),
                "app.py": 'from fastapi import FastAPI\napp = FastAPI()\n@app.get("/health")\ndef health():\n    return {"ok": True}\n',
            }, 1, 1, 0),
            "empty-next-pages": ({"pages/api/.keep": ""}, 0, 0, 0),
            "express": ({"app.js": 'const app = require("express")();\napp.get("/health", (_req, res) => res.json({ok: true}));\n'}, 0, 0, 1),
        }
        for name, (files, specs, python_routes, node_routes) in cases.items():
            with self.subTest(case=name):
                target = self.root / name
                target.mkdir()
                for filename, body in files.items():
                    destination = target / filename
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    destination.write_text(body)
                scan = self.root / (name + "-scan")
                result = subprocess.run(
                    ["bash", str(SCRIPTS / "run-api-discovery.sh"), str(target)],
                    env=dict(os.environ, TARGET_DIR=str(target), SCAN_DIR=str(scan)),
                    capture_output=True, text=True, timeout=60,
                )
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                self.assertNotIn("integer expression expected", result.stderr)
                report = json.loads((scan / "api/api-discovery.json").read_text())
                summary = report["summary"]
                self.assertEqual(summary["total_specs_found"], specs)
                self.assertEqual(summary["python_routes"], python_routes)
                self.assertEqual(summary["nodejs_routes"], node_routes)
                self.assertEqual(summary["total_endpoints_discovered"], specs + python_routes + node_routes)
                self.assertEqual(len(report["discovery_methods"]["code_routes"]["python"]), python_routes)
                self.assertEqual(len(report["discovery_methods"]["code_routes"]["nodejs"]), node_routes)

    def test_native_xeol_uses_validated_provider_data(self):
        spec = importlib.util.spec_from_file_location("xeol_database", SCRIPTS / "prepare-xeol-db.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        catalog = {
            "schema_version": "1.2.1",
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "total": 1,
            "result": [{
                "name": "python", "label": "Python",
                "links": {"html": "https://endoflife.date/python"},
                "identifiers": [
                    {"type": "purl", "id": "pkg:generic/python"},
                    {"type": "cpe", "id": "cpe:2.3:a:python:python"},
                ],
                "releases": [
                    {"name": "3.14", "isEol": False, "eolFrom": None,
                     "isLts": False, "latest": None, "releaseDate": "2025-10-07"},
                    {"name": "3.7", "isEol": True, "eolFrom": "2023-06-27",
                     "isLts": False, "latest": None, "releaseDate": "2018-06-27"},
                ],
            }],
        }
        archive = self.root / "xeol-db.tar.gz"
        module.build_archive(json.dumps(catalog).encode(), archive)
        environment = dict(
            os.environ, XEOL_DB_CACHE_DIR=str(self.root / "xeol-cache"),
            XEOL_DB_AUTO_UPDATE="false", XEOL_CHECK_FOR_APP_UPDATE="false",
            XEOL_DB_VALIDATE_BY_HASH_ON_START="true", XEOL_DB_VALIDATE_AGE="true",
            XEOL_DB_MAX_ALLOWED_BUILT_AGE="120h",
        )
        for command in (["xeol", "db", "import", str(archive)], ["xeol", "db", "status"]):
            result = subprocess.run(command, env=environment, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        for version, count in (("3.7.17", 1), ("3.14.0", 0)):
            with self.subTest(version=version):
                bom = self.root / "fixture.cdx.json"
                bom.write_text(json.dumps({
                    "bomFormat": "CycloneDX", "specVersion": "1.4", "version": 1,
                    "components": [{"type": "library", "name": "python", "version": version,
                                    "purl": f"pkg:generic/python@{version}"}],
                }))
                result = subprocess.run(
                    ["xeol", "sbom:" + str(bom), "-o", "json"], env=environment,
                    capture_output=True, text=True, timeout=60,
                )
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(len(json.loads(result.stdout)["matches"]), count)
        database = self.root / "xeol-cache/1/xeol.db"
        with database.open("ab") as output:
            output.write(b"controlled corruption")
        result = subprocess.run(
            ["xeol", "db", "status"], env=environment, capture_output=True, text=True, timeout=30,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("checksum", (result.stdout + result.stderr).lower())

    def test_actual_image_imports_source_bound_oci(self):
        result = self.run_import(self.archive(self.revision))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        summary = json.loads((self.root / "build/build-summary.json").read_text())
        self.assertEqual(summary["source_revision"], self.revision)
        self.assertEqual(summary["mode"], "container_build")
        self.assertEqual(summary["runtime"], "external_oci_builder")

    def test_wrong_source_is_rejected(self):
        result = self.run_import(self.archive("wrong-source"))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("source revision", result.stderr)
        self.assertFalse((self.root / "build/build-summary.json").exists())

    def test_native_trivy_reads_verified_oci_layout(self):
        layout = self.root / "oci-layout"
        result = subprocess.run([
            sys.executable, str(SCRIPTS / "import-build-archive.py"),
            str(self.archive(self.revision)), str(self.target), str(self.root / "build"),
            "--oci-layout", str(layout),
        ], capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        result = subprocess.run([
            "trivy", "image", "--input", str(layout), "--scanners", "secret",
            "--offline-scan", "--skip-db-update", "--skip-java-db-update",
            "--skip-check-update", "--format", "json",
        ], capture_output=True, text=True, timeout=60)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout)["ArtifactType"], "container_image")

    def test_corrupt_layer_is_rejected(self):
        result = self.run_import(self.archive(self.revision, corrupt=True))
        self.assertNotEqual(result.returncode, 0)
        self.assertFalse((self.root / "build/build-summary.json").exists())

    def test_actual_image_structured_stig_contract(self):
        spec = importlib.util.spec_from_file_location("runtime_stig", SCRIPTS / "run-stig-assessment.py")
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
        os.environ["EPYON_AI_STRUCTURED_OUTPUT"] = "true"
        control = {"vuln_id": "V-1"}
        options = module._structured_kwargs(module._assessment_schema([control]))
        self.assertEqual(options["reasoning_effort"], "none")
        self.assertEqual(options["response_format"]["type"], "json_schema")
        valid = {"vuln_id": "V-1", "status": "Open", "evidence": "Controlled fixture evidence", "confidence": 90}
        self.assertEqual(module._validate_batch([valid], [control]), [valid])
        self.assertEqual(module._assessment_schema([control])["required"], ["V-1"])
        self.assertEqual(module._decode_assessments(json.dumps({"V-1": valid}), [control]), [valid])
        with self.assertRaises(ValueError):
            module._decode_assessments('{"V-1":' + json.dumps(valid) + ',"V-1":' + json.dumps(valid) + '}', [control])
        with self.assertRaises(ValueError):
            module._decode_assessments(json.dumps({"V-1": {**valid, "vuln_id": "V-2"}}), [control])
        with self.assertRaises(ValueError):
            module._validate_batch([valid, valid], [control])
        with self.assertRaises(ValueError):
            module._validate_batch([{**valid, "confidence": 101}], [control])

    def test_completed_policy_findings_are_retained(self):
        (self.target / "README.md").write_text("# Controlled model card with missing sections\n")
        (self.target / "Dockerfile").write_text("FROM scratch\nUSER root\n")
        for script, tool in (
            ("run-modelcard-check.sh", "modelcard"),
            ("run-inference-security-scan.sh", "inference-security"),
        ):
            with self.subTest(tool=tool):
                scan = self.root / tool
                result = subprocess.run(
                    ["bash", str(SCRIPTS / script), "--report-only"],
                    env=dict(os.environ, TARGET_DIR=str(self.target), SCAN_DIR=str(scan), SCAN_ID="fixture"),
                    capture_output=True, text=True, timeout=30,
                )
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                report = json.loads((scan / tool / (tool + "-results.json")).read_text())
                self.assertTrue(report["findings"])

    def test_persistent_cache_and_stig_invalidation(self):
        spec = importlib.util.spec_from_file_location("runtime_performance", SCRIPTS / "run-stig-assessment.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        cache = module._scan_cache_module().JsonCache(self.root / "cache", ttl=60)
        cache.put("CVE-2026-1234", {"id": "CVE-2026-1234"})
        self.assertEqual(cache.get("CVE-2026-1234"), {"id": "CVE-2026-1234"})
        with patch.dict(os.environ, {"EPYON_STIG_MODEL_REVISION": "a" * 64}):
            key = module._stig_reuse_key(str(self.target), {"model": "fixture"})
            self.assertIsNotNone(key)
            self.assertEqual(key, module._stig_reuse_key(str(self.target), {"model": "fixture"}))
            (self.target / "README").write_text("Changed security source\n")
            self.assertNotEqual(key, module._stig_reuse_key(str(self.target), {"model": "fixture"}))

    def test_parallel_batch_order_and_failure_visibility(self):
        spec = importlib.util.spec_from_file_location("runtime_parallel", SCRIPTS / "run-stig-assessment.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)

        def result(batch):
            if batch == 2:
                raise ValueError("Controlled incomplete batch")
            return batch

        results = list(module._initial_batch_calls([1, 2, 3], result, workers=2))
        self.assertEqual(results[0], 1)
        self.assertIsInstance(results[1], ValueError)
        self.assertEqual(results[2], 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
