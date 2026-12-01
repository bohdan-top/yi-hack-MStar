import hashlib
import importlib.util
import io
import json
from pathlib import Path
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import call, patch
from types import SimpleNamespace

spec = importlib.util.spec_from_file_location("runner", Path(__file__).with_name("run.py"))
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class RunnerTests(unittest.TestCase):
    def test_native_docker_retries_process_and_socket_readiness(self):
        socket = "unix:///var/run/docker.sock"
        info = ("docker", "--host", socket, "info", "--format", "{{.DockerRootDir}}")
        daemon_missing = subprocess.CalledProcessError(1, ("pgrep", "-x", "dockerd"))
        slow_socket = subprocess.TimeoutExpired(info, 2)
        with patch.dict(runner.os.environ, clear=True), \
                patch.object(runner.time, "sleep") as sleep, \
                patch.object(runner, "call", side_effect=[socket, daemon_missing, "123", slow_socket,
                                                        "123", "/var/lib/docker"]) as probe:
            self.assertEqual(runner.wait_for_native_docker(), Path("/var/lib/docker"))
        self.assertEqual(sleep.call_args_list, [call(1), call(1)])
        self.assertEqual(probe.call_args_list[1:], [call("pgrep", "-x", "dockerd", timeout=1),
            call("pgrep", "-x", "dockerd", timeout=1), call(*info, timeout=2),
            call("pgrep", "-x", "dockerd", timeout=1), call(*info, timeout=2)])

    def test_native_docker_rejects_remote_context_and_host_overrides(self):
        with patch.dict(runner.os.environ, clear=True), \
                patch.object(runner, "call", return_value="ssh://somewhere.invalid") as probe:
            with self.assertRaisesRegex(runner.fw.Blocked, "Native local Docker socket required"):
                runner.wait_for_native_docker()
            probe.assert_called_once_with("docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}")
        for override in ("DOCKER_HOST", "DOCKER_CONTEXT"):
            with self.subTest(override=override), patch.dict(runner.os.environ, {override: "set"}, clear=True), \
                    patch.object(runner, "call") as probe:
                with self.assertRaisesRegex(runner.fw.Blocked, "Unset Docker host/context overrides"):
                    runner.wait_for_native_docker()
                probe.assert_not_called()

    def test_native_docker_wait_is_bounded(self):
        socket = "unix:///var/run/docker.sock"
        daemon_missing = subprocess.CalledProcessError(1, ("pgrep", "-x", "dockerd"))
        with patch.dict(runner.os.environ, clear=True), \
                patch.object(runner.time, "sleep") as sleep, \
                patch.object(runner, "call", side_effect=[socket] + [daemon_missing] * 10) as probe:
            with self.assertRaisesRegex(runner.fw.Blocked, "Native dockerd did not become ready"):
                runner.wait_for_native_docker()
        self.assertEqual(sleep.call_count, 9)
        self.assertEqual(probe.call_count, 11)

    def test_module_diagnostic_is_verified_separately_and_cannot_resume_as_firmware(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            key = dict(entrypoint='a'*40, lock='b'*64, image='sha256:'+'c'*64, cpus=6, memory_gib=8,
                       patch='d'*64)
            (root / 'diagnostic.tar').write_bytes(b'synthetic module output')
            hashes = {'diagnostic.tar': runner.fw.digest(root / 'diagnostic.tar')}
            data = dict(target='y203c', source_sha=runner.fw.BASE, entrypoint_sha=key['entrypoint'],
                        lock_sha256=key['lock'], builder_image=key['image'], requested_cpus=6,
                        requested_memory_gib=8, patch_sha256=key['patch'], release_approved=False,
                        execution_kind='module-diagnostic', diagnostic_module='jq', output_sha256=hashes)
            runner.atomic_json(root / 'metadata.json', data)
            self.assertEqual(runner.verify_diagnostic_output(root, key, 'jq'), hashes)
            with self.assertRaises(runner.fw.Blocked):
                runner.verify_outputs(root, key)
            with self.assertRaises(runner.fw.Blocked):
                runner.verify_diagnostic_output(root, key, 'rRTSPServer')
            with self.assertRaises(runner.fw.Blocked):
                runner.verify_diagnostic_output(root, {**key, 'patch': 'e'*64}, 'jq')
            (root / 'diagnostic.tar').write_bytes(b'tampered')
            with self.assertRaises(runner.fw.Blocked):
                runner.verify_diagnostic_output(root, key, 'jq')

    def test_container_limits_and_existing_isolation(self):
        with patch.object(runner.os, "sched_getaffinity", return_value=set(range(8)), create=True), \
                patch.object(runner.os, "getuid", return_value=1000, create=True), \
                patch.object(runner.os, "getgid", return_value=1000, create=True):
            args = runner.fw.docker_args("sha256:" + "a" * 64, "/stage", "/work", 6, 8)
            for flag, value in (("--cpus", "6"), ("--cpuset-cpus", "0,1,2,3,4,5"),
                                ("--memory", "8g"), ("--memory-swap", "8g")):
                self.assertEqual(args[args.index(flag) + 1], value)
            self.assertIn("--network=none", args)
            self.assertIn("--pull=never", args)
            with self.assertRaises(runner.fw.Blocked):
                runner.fw.docker_args("image", "/stage", "/work", 9, 8)

    def test_resume_rejects_tampered_output_and_changed_key(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            key = {"entrypoint": "a" * 40, "lock": "b" * 64, "image": "sha256:" + "c" * 64,
                   "cpus": 6, "memory_gib": 8}
            for name in runner.NAMES[:2]:
                (root / name).write_bytes(name.encode())
            with tarfile.open(root / runner.NAMES[2], "w:gz") as archive:
                for name in runner.NAMES[:2]:
                    data = (root / name).read_bytes()
                    info = tarfile.TarInfo(name)
                    info.size = len(data)
                    archive.addfile(info, io.BytesIO(data))
            hashes = {name: runner.fw.digest(root / name) for name in runner.NAMES}
            runner.atomic_json(root / "metadata.json", {
                "target": "y203c", "source_sha": runner.fw.BASE,
                "entrypoint_sha": key["entrypoint"], "lock_sha256": key["lock"],
                "builder_image": key["image"], "requested_cpus": 6,
                "requested_memory_gib": 8, "output_sha256": hashes,
                "release_approved": False, "observation_id": "d" * 32})
            self.assertEqual(runner.verify_outputs(root, key), hashes)
            with self.assertRaises(runner.fw.Blocked):
                runner.verify_outputs(root, {**key, "patch": "e" * 64})
            patched_metadata = json.loads((root / "metadata.json").read_text())
            patched_metadata["patch_sha256"] = "e" * 64
            runner.atomic_json(root / "metadata.json", patched_metadata)
            self.assertEqual(runner.verify_outputs(root, {**key, "patch": "e" * 64}), hashes)
            with self.assertRaises(runner.fw.Blocked):
                runner.verify_outputs(root, key)
            del patched_metadata["patch_sha256"]
            runner.atomic_json(root / "metadata.json", patched_metadata)
            with self.assertRaises(runner.fw.Blocked):
                runner.verify_outputs(root, {**key, "cpus": 4})
            checkpoint = root / "checkpoint.json"
            # The fixture directory is selected through a task-owned primary name.
            with patch.object(runner, "verify_outputs", wraps=runner.verify_outputs):
                # A normal output name is required; use a real primary child.
                primary = root / ("primary-" + "d" * 32)
                primary.mkdir()
                for name in (*runner.NAMES, "metadata.json"):
                    (primary / name).write_bytes((root / name).read_bytes())
                row = dict(network="none", readonly_root=True, readonly_inputs=True, samples=1,
                           observation_id="d" * 32, image=key["image"], peak_cpu_percent=1.0,
                           peak_memory_bytes=10, peak_workspace_apparent_bytes=20,
                           runtime=dict(cpu_max="600000 100000", affinity_cpu_count=6,
                               memory_max=8*1024**3, memory_swap_max=0, interfaces=["lo"],
                               external_connection_blocked=True, no_new_privileges="1",
                               seccomp="2", cap_eff="000000000000000b", nproc="1",
                               makeflags="-j1", download_guard_rejected=True,
                               real_unexpected_download_marker_absent=True, mtd_devices_absent=True))
                saved = {"key": key, "directory": primary.name, "hashes": hashes,
                         "metadata_sha256": runner.fw.digest(primary / "metadata.json"),
                         "container_observations": [row]}
                for bad in (None, [], [None], [{"runtime": None}], [row, row],
                            [{**row, "readonly_inputs": False}],
                            [{**row, "observation_id": "e" * 32}],
                            [{**row, "peak_cpu_percent": "not numeric"}],
                            [{**row, "peak_cpu_percent": 10**400}],
                            [{**row, "peak_cpu_percent": float("nan")}]):
                    runner.atomic_json(checkpoint, {**saved, "container_observations": bad})
                    report = {}
                    self.assertIsNone(runner.resume_primary(checkpoint, root, key, report))
                    self.assertTrue(report["checkpoint_invalidated"])
                    self.assertNotIn("container_observations", report)
                runner.atomic_json(checkpoint, saved)
                report = {}
                self.assertEqual(runner.resume_primary(checkpoint, root, key, report), (primary, hashes))
                self.assertTrue(report["primary_resumed"])
                self.assertEqual(report["container_observations"], [row])
                # A changed metadata digest invalidates the checkpoint before reuse.
                runner.atomic_json(checkpoint, {**saved, "metadata_sha256": "0" * 64})
                report = {}
                self.assertIsNone(runner.resume_primary(checkpoint, root, key, report))
                self.assertTrue(report["checkpoint_invalidated"])
                runner.atomic_json(checkpoint, saved)
                report = {}
                self.assertIsNone(runner.resume_primary(checkpoint, root, {**key, "cpus": 4}, report))
                self.assertTrue(report["checkpoint_invalidated"])
                (primary / runner.NAMES[0]).write_bytes(b"tampered")
                report = {}
                self.assertIsNone(runner.resume_primary(checkpoint, root, key, report))
                self.assertTrue(report["checkpoint_invalidated"])
            (root / runner.NAMES[0]).write_bytes(b"tampered")
            with self.assertRaises(runner.fw.Blocked):
                runner.verify_outputs(root, key)

    def test_non_inventory_download_rejected_before_network(self):
        entry = {"path": "src/fake/x.tar.gz", "source": "https://example.invalid/x.tar.gz",
                 "version": "1", "sha256": hashlib.sha256(b"x").hexdigest()}
        with patch.object(runner.urllib.request, "urlopen") as network:
            with self.assertRaises(runner.fw.Blocked):
                runner.approved_download(entry, Path("/tmp/not-created"), 1, (), {})
            network.assert_not_called()


    def test_cache_hit_and_corrupted_cache_recovery(self):
        payload = b"synthetic dependency"
        entry = {"path": "src/example/archive.tar.gz", "source": "https://example.invalid/archive.tar.gz",
                 "version": "fixture", "sha256": hashlib.sha256(payload).hexdigest()}
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            inputs, cache = root / "inputs", root / "cache"
            inputs.mkdir()
            cache.mkdir()
            cached = cache / entry["sha256"]
            cached.write_bytes(payload)
            stats = {"verified_cache_hits": 0, "verified_local_inputs": 0, "downloaded_bytes": 0}
            with patch.object(runner.fw, "validate_lock", return_value=[entry]), \
                    patch.object(runner, "approved_download") as download:
                runner.prepare_inputs({}, runner.fw.BASE, inputs, cache, root / "snapshot", 1, (), stats)
                download.assert_not_called()
                self.assertEqual(stats["verified_cache_hits"], 1)
                self.assertEqual((root / "snapshot" / entry["path"]).read_bytes(), payload)
                cached.write_bytes(b"corrupted")
                download.side_effect = lambda entry, dest, *rest: dest.write_bytes(payload)
                runner.prepare_inputs({}, runner.fw.BASE, inputs, cache, root / "recovered", 1, (), stats)
                download.assert_called_once()
                self.assertEqual(stats["verified_cache_hits"], 1)
                self.assertEqual((root / "recovered" / entry["path"]).read_bytes(), payload)

    def test_interrupted_download_discards_partial_and_retains_existing_cache(self):
        payload = b"synthetic dependency"
        entry = {"path": "src/example/archive.tar.gz", "source": "https://example.invalid/archive.tar.gz",
                 "version": "fixture", "sha256": hashlib.sha256(payload).hexdigest()}
        class InterruptedResponse:
            def __enter__(self): return self
            def __exit__(self, *args): pass
            def geturl(self): return entry["source"]
            def read(self, size): raise OSError("synthetic interruption")
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp) / entry["sha256"]
            dest.write_bytes(b"retained")
            with patch.object(runner.fw, "read_inventory", return_value={"files": [entry]}), \
                    patch.object(runner.urllib.request, "urlopen", return_value=InterruptedResponse()):
                with self.assertRaises(OSError):
                    runner.approved_download(entry, dest, 1, (), {"downloaded_bytes": 0})
            self.assertEqual(dest.read_bytes(), b"retained")
            self.assertEqual(list(Path(tmp).iterdir()), [dest])

    def test_interrupted_checkpoint_write_is_atomic(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "checkpoint.json"
            runner.atomic_json(path, {"retained": True})
            with patch.object(runner.os, "replace", side_effect=OSError("synthetic interruption")):
                with self.assertRaises(OSError):
                    runner.atomic_json(path, {"retained": False})
            self.assertEqual(json.loads(path.read_text()), {"retained": True})
            self.assertEqual(list(Path(tmp).iterdir()), [path])

    def test_windows_execution_fails_closed_before_input_access(self):
        with patch.object(runner.sys, "platform", "win32"):
            with self.assertRaisesRegex(runner.fw.Blocked, "WSL2 Linux required"):
                runner.run(SimpleNamespace(), {})


if __name__ == "__main__":
    unittest.main()
