import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "scripts/extract-images.sh").read_text()
EXTRACTION = SOURCE.split(
    '  echo "$CHART_VALUES" | awk -v appver="$APP_VERSION" ', 1
)[1].split('>> "$IMAGES_FILE"', 1)[0]
COMMAND = 'echo "$CHART_VALUES" | awk -v appver="$APP_VERSION" ' + EXTRACTION


class ExtractedImageTests(unittest.TestCase):
    def test_bigbang_source_failures_preserve_previous_manifest(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            source = root / "upstream"
            source.mkdir()
            values = root / "values.yaml"
            values.write_text("bigbang: {git: {tag: '1.0'}}\n")
            output = root / "manifest.json"
            previous = '[{"source":"example.org/kept:1","clobber":true}]\n'
            output.write_text(previous)
            env = {**os.environ, "PATH": f"{root}:{os.environ['PATH']}",
                   "BB_GIT_REPO": source.as_uri(), "BB_OCI_REGISTRY": "oci://mirror.invalid/charts"}
            cmd = ["bash", ROOT / "scripts/extract-images.sh", "--quartz-values", values, "--output", output]

            def fails_with(message):
                result = subprocess.run(cmd, env=env, capture_output=True, text=True)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(message, result.stderr)
                self.assertEqual(output.read_text(), previous)

            fails_with("could not read BigBang 1.0")
            subprocess.run(["git", "init", "-q", source], check=True)
            for path, data in {"chart/values.yaml": "pkg: {helmRepo: {chartName: demo, tag: v1}}\n",
                               "base/flux/kustomization.yaml": "images: [{newName: demo, newTag: v1}]\n"}.items():
                target = source / path
                target.parent.mkdir(parents=True)
                target.write_text(data)
            subprocess.run(["git", "-C", source, "add", "."], check=True)
            subprocess.run(["git", "-C", source, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
                            "commit", "-qm", "test fixture"], check=True)
            subprocess.run(["git", "-C", source, "tag", "1.0"], check=True)
            helm = root / "helm"
            helm.write_text('#!/bin/sh\nprintf "%s\\n" "$*" >&2\nexit 1\n')
            helm.chmod(0o700)
            fails_with("show values oci://mirror.invalid/charts/demo --version v1")
            helm.write_text("#!/bin/sh\nexit 0\n")
            fails_with("could not read BigBang chart demo:v1")

    def test_baseline_upgrade_images_survive_framework_main_extraction(self):
        auxiliary = "KNOWN_OPERATOR_IMAGES=(" + SOURCE.split(
            "KNOWN_OPERATOR_IMAGES=(", 1
        )[1].split("\n)", 1)[0] + "\n)"
        result = subprocess.run(
            ["bash", "-euc", auxiliary + '\nprintf "%s\\n" "${KNOWN_OPERATOR_IMAGES[@]}"'],
            text=True,
            capture_output=True,
            check=True,
        )
        required = {
            "ghcr.io/metrostar/quartz-pkgs/build-tools@sha256:a38bcf9595dc06241a9a2c480b0c27eb3fb8219c923cd9160c9a22a3b0e33894",
            "ghcr.io/metrostar/quartz-pkgs/quartz-evaluator:source-38e584e3fd6a-r4",
            "ghcr.io/metrostar/quartz-pkgs/quartz-evaluator:source-38e584e3fd6a-r5",
            "ghcr.io/metrostar/quartz-pkgs/quartz-evaluator:source-38e584e3fd6a-r6",
            "registry1.dso.mil/ironbank/opensource/ollama/ollama:0.40.12",
            "docker.io/jenkins/inbound-agent:3355.v388858a_47b_33-22-jdk21",
            "public.ecr.aws/karpenter/controller:1.15.1",
            "ghcr.io/kedacore/keda-admission-webhooks:2.21.0",
            "ghcr.io/kedacore/keda-metrics-apiserver:2.21.0",
            "ghcr.io/kedacore/keda:2.21.0",
            "ghcr.io/k8sgpt-ai/k8sgpt:v0.4.33",
            "quay.io/argoprojlabs/argocd-image-updater:v1.2.1",
            "docker.io/sonarsource/sonar-scanner-cli:12.4.0.4321_8.4.0@sha256:6e6eca4d552695a98fb7dab84f0c1bd0885ebbfe272654d1552e24bd7f452d51",
            "docker.io/owasp/dependency-check:13.0.0@sha256:0e8f69ad5b00d62000937f4e57189812343f6903d9c83ee712012d51542a020a",
            "docker.io/postgres:17-alpine@sha256:b0f9560a2de083e2cc7382e75f808c7381a32852a7ec49117deedb300e552b24",
            "docker.io/node:24.18.0-bookworm-slim",
            "docker.io/apache/kafka:4.1.2@sha256:5cc2a2fd93fa2687b44015eee04fb2c3edd9e526bd64bf8bec5ff1e268772e0e",
            "docker.io/maven:3.9.11-eclipse-temurin-21@sha256:6fdc855a6ed81d288ca7ca37ac6ff5e9308b612485c0801d70b25a858c83d237",
            "docker.io/docker:28.5.2-dind",
            "docker.io/prom/blackbox-exporter:v0.27.0",
            "docker.io/velero/velero-plugin-for-aws:v1.13.1",
            "cr.agentgateway.dev/controller:v1.7.0",
            "cr.agentgateway.dev/agentgateway:v1.7.0",
            "registry1.dso.mil/ironbank/opensource/keycloak/keycloak:26.7.2",
        }
        self.assertTrue(required.issubset(result.stdout.splitlines()))
        manifest = json.loads((ROOT / "src/ironbank/image-manifest.json").read_text())
        self.assertTrue(required.issubset({image["source"] for image in manifest}))

    def extract(self, values, version):
        result = subprocess.run(
            ["bash", "-euc", COMMAND],
            env={**os.environ, "CHART_VALUES": values, "APP_VERSION": version},
            text=True,
            capture_output=True,
            check=True,
        )
        return result.stdout.splitlines()

    def test_split_registry_repository_and_name_are_combined(self):
        self.assertEqual(self.extract(
            'image:\n  registry: docker.io\n  repository: library\n'
            '  name: postgres\n  tag: "18.3-alpine"\n', "0.9.4"
        ), ["docker.io/library/postgres:18.3-alpine"])

    def test_chart_default_tags_match_the_rendered_helpers(self):
        for repository, version in (
            ("registry.k8s.io/external-dns/external-dns", "0.21.0"),
            ("nvcr.io/nvidia/k8s-device-plugin", "0.17.1"),
        ):
            with self.subTest(repository=repository):
                self.assertEqual(self.extract(
                    f'image:\n  repository: {repository}\n  tag: ""\n', version
                ), [f"{repository}:v{version}"])

    def test_explicit_tags_and_other_default_tags_are_preserved(self):
        for repository, tag, version, expected in (
            ("nvcr.io/nvidia/k8s-device-plugin", "custom", "0.17.1", "custom"),
            ("registry.k8s.io/external-dns/external-dns", "", "v0.21.0", "v0.21.0"),
            ("docker.io/example/controller", "", "0.21.0", "0.21.0"),
        ):
            with self.subTest(repository=repository, tag=tag):
                self.assertEqual(self.extract(
                    f'image:\n  repository: {repository}\n  tag: "{tag}"\n', version
                ), [f"{repository}:{expected}"])

    def test_name_does_not_leak_into_later_repository_entries(self):
        self.assertEqual(self.extract(
            'first:\n  registry: docker.io\n  repository: library\n'
            '  name: postgres\n  tag: "18.3-alpine"\n'
            'second:\n  repository: quay.io/example/controller\n  tag: "1.2.3"\n',
            "0.9.4",
        ), ["docker.io/library/postgres:18.3-alpine", "quay.io/example/controller:1.2.3"])

    def test_missing_tag_and_app_version_do_not_produce_a_bare_v_tag(self):
        self.assertEqual(self.extract(
            'image:\n  repository: nvcr.io/nvidia/k8s-device-plugin\n  tag: ""\n', ""
        ), [])

    def test_short_diff_summaries_do_not_turn_success_into_failure(self):
        for old, new in (
            (["old"], ["new"]), (["old"], ["old", "new"]),
            (["old", "removed"], ["old"]), (["old"], ["old"]),
        ):
            with self.subTest(old=old, new=new), tempfile.TemporaryDirectory() as directory:
                output = Path(directory) / "manifest.json"
                output.write_text(json.dumps([{"source": source} for source in new]))
                subprocess.run(
                    ["bash", "-euc", SOURCE[SOURCE.index("FINAL_COUNT="):]],
                    env={
                        **os.environ,
                        "EXISTING_MANIFEST": json.dumps([{"source": source} for source in old]),
                        "OUTPUT_PATH": str(output),
                    },
                    text=True,
                    capture_output=True,
                    check=True,
                )


if __name__ == "__main__":
    unittest.main()
