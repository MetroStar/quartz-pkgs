#!/usr/bin/env python3
"""Verify build-time scanner patches and optionally a locally built runtime image."""

import argparse
import importlib.util
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import unittest


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--image", help="Also smoke-test a locally built runtime image with Docker")
    args = parser.parse_args()
    source = args.source.resolve()
    if not (source / "epyon.sh").is_file():
        parser.error(f"not an Epyon source checkout: {source}")
    dockerfile = Path(__file__).resolve().parents[1] / "src/quartz-evaluator/Dockerfile"
    blocks = re.findall(r"^RUN python3 - <<'PY'\n(.*?)^PY$", dockerfile.read_text(), re.M | re.S)
    if not blocks:
        raise SystemExit(f"no patch blocks found in {dockerfile}")
    with tempfile.TemporaryDirectory(prefix="quartz-evaluator-patches-") as directory:
        app = Path(directory) / "app"
        shutil.copytree(source, app, ignore=shutil.ignore_patterns(".git"))
        patch = dockerfile.parent / "stig-keyed-output.patch"
        subprocess.run(["git", "apply", "--check", str(patch)], cwd=app, check=True)
        subprocess.run(["git", "apply", str(patch)], cwd=app, check=True)
        for index, block in enumerate(blocks, 1):
            script = Path(directory) / f"patch-{index}.py"
            script.write_text(block.replace("/app/", f"{app}/"))
            subprocess.run(["python3", str(script)], check=True)
        patched = [
            script
            for script in (app / "scripts/shell").glob("*.sh")
            if script.read_bytes() != (source / script.relative_to(app)).read_bytes()
        ]
        for script in patched:
            subprocess.run(["bash", "-n", str(script)], check=True)
        runtime_tests = dockerfile.parents[2] / "scripts/test-quartz-evaluator-runtime.py"
        spec = importlib.util.spec_from_file_location("evaluator_runtime_tests", runtime_tests)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        module.SCRIPTS = app / "scripts/shell"
        suite = unittest.TestSuite([
            module.EvaluatorRuntimeTests("test_native_api_discovery_preserves_numeric_counts"),
            module.EvaluatorRuntimeTests("test_actual_image_structured_stig_contract"),
            module.EvaluatorRuntimeTests("test_optional_enrichment_skip_is_explicit_and_preserves_findings"),
            module.EvaluatorRuntimeTests("test_secret_values_stay_out_of_logs_and_reports"),
        ])
        if not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful():
            raise SystemExit("Native API discovery fixture failed against patched scanner source")
    print(f"Verified {len(blocks)} patch block(s) and {len(patched)} patched shell scripts")
    if args.image:
        subprocess.run(
            [
                "docker", "run", "--rm", "--network", "none",
                "--cap-drop", "ALL", "--security-opt", "no-new-privileges",
                args.image, "sh", "-ec",
                """test "$(id -u)" = 1000
test ! -S /var/run/docker.sock
touch /data/scans/runtime-write-test
python3 -m pip check
python3 -c 'from web.api.main import app; assert app.title == "Quartz Evaluator Web"'
for tool in git jq nmap node npm java sonar-scanner-npm syft grype trivy trufflehog xeol helm clamscan freshclam checkov picklescan; do
    command -v "$tool"
done
sonar-scanner-npm --version
npm ls --omit=dev --prefix /opt/sonar-scanner
node -e 'if (require("/opt/sonar-scanner/node_modules/node-forge/package.json").version !== "1.4.3") process.exit(1)'
checkov --version
clamscan --version
""",
            ],
            check=True,
        )
        print(f"Verified default entrypoint, non-root runtime, Python dependencies and tools in {args.image}")


if __name__ == "__main__":
    main()
