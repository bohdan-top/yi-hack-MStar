"""Static first-stage checks; not firmware or hardware acceptance."""
from pathlib import Path
import importlib.util
import os
import re
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
HACK = ROOT / "src/static/static/home/yi-hack"


class LocalDefaults(unittest.TestCase):
    def test_shipped_and_fallback_defaults(self):
        shipped = (HACK / "etc/system.conf").read_text()
        fallback = (HACK / "script/check_conf.sh").read_text().split('PARMS1="', 1)[1].split('"', 1)[0]
        required = {
            "HTTPD": "no", "TELNETD": "no", "SSHD": "no", "FTPD": "no",
            "MDNSD": "no", "DISABLE_CLOUD": "yes", "REC_WITHOUT_CLOUD": "yes",
            "RTSP": "no", "RTSP_AUDIO": "no", "SPEAKER_AUDIO": "no",
            "SNAPSHOT": "no", "ONVIF": "no", "ONVIF_WSDD": "no", "NTPD": "no",
            "NTP_SERVER": "", "MQTT": "no",
        }
        for config in (shipped, fallback):
            for key, value in required.items():
                with self.subTest(key=key):
                    self.assertEqual(re.findall(r"^" + key + r"=(.*)$", config, re.M), [value])
            for key in ("USERNAME", "PASSWORD"):
                self.assertEqual(re.findall(r"^" + key + r"=(.*)$", config, re.M), [""])

    def test_removed_automatic_boot_paths(self):
        boot = (HACK / "script/system.sh").read_text()
        watchdog = (HACK / "script/wd.sh").read_text()
        for forbidden in ("/tmp/sd/yi-hack/bin", "/tmp/sd/yi-hack/sbin",
                          "/tmp/sd/yi-hack/lib", "/tmp/sd/yi-hack/startup.sh",
                          "mqtt_advertise/startup.sh", "$START_STOP_SCRIPT mqtt start"):
            self.assertNotIn(forbidden, boot)
        self.assertNotRegex(watchdog, r"(?m)^\s+check_mqtt\s*$")
        self.assertIn('[ "$(get_config RTSP_PORT)" = 554 ] || exit 1', watchdog)
        self.assertIn("RTSP_PORT_NUMBER=554", watchdog)

    def test_motion_start_and_boot_order(self):
        boot = (HACK / "script/system.sh").read_text()
        self.assertNotIn(".fw_upgrade", boot)
        self.assertEqual(boot.count("./cloud &"), 1)
        self.assertLess(boot.index('wait "$buffer_pid"'), boot.index("mp4record start"))
        self.assertLess(boot.index("mp4record start"), boot.index("rtsp start"))
        service = (HACK / "script/service.sh").read_text()
        self.assertLess(service.index("ipc_cmd -v detect"), service.index("./mp4record"))
        rc = (HACK / "../.."/"rootfs/etc/init.d/rcS").resolve().read_text()
        self.assertIn("./init.sh || exit 1", rc)
        self.assertIn("ulimit -c 0", rc)

    def test_legacy_config_and_data_only_sd_provisioning(self):
        with tempfile.TemporaryDirectory() as work:
            etc = Path(work)
            sd_config = etc / "yi-rtsp.conf"
            script = (HACK / "script/check_conf.sh").read_text()
            script = script.replace("/home/yi-hack/etc/", work + "/").replace(
                "/tmp/sd/yi-rtsp.conf", str(sd_config)
            )
            system = etc / "system.conf"
            system.write_text(
                "HTTPD=yes\nHTTPD=yes\nDISABLE_CLOUD=no\nRTSP_ALT=go2rtc\n"
                "CRONTAB=legacy\nRTSP_PORT=8554\nRTSP_PORT=8555\nRTSP=yes\nUSERNAME=viewer\nPASSWORD=synthetic-secret\n"
            )
            subprocess.run(["sh", "-c", script], check=True)
            data = system.read_text().splitlines()
            for item in ("HTTPD=no", "DISABLE_CLOUD=yes", "RTSP_ALT=standard",
                         "CRONTAB=", "RTSP_PORT=554", "RTSP=yes", "USERNAME=viewer", "PASSWORD=synthetic-secret"):
                self.assertEqual(data.count(item), 1)
            self.assertFalse(any(line in ("RTSP_PORT=8554", "RTSP_PORT=8555") for line in data))
            self.assertEqual(system.stat().st_mode & 0o777, 0o600)
            sd_config.write_text("USERNAME=other\nPASSWORD=secret-example\nRTSP_AUDIO=aac\nCRONTAB=bad\n")
            result = subprocess.run(["sh", "-x", "-c", script], check=True, capture_output=True)
            self.assertNotIn(b"secret-example", result.stderr)
            self.assertNotIn("USERNAME=other", system.read_text().splitlines())
            self.assertTrue(sd_config.exists())
            sd_config.write_bytes(b"USERNAME=other\r\nPASSWORD=secret-example\r\nRTSP_AUDIO=aac\r\n")
            subprocess.run(["sh", "-c", script], check=True)
            self.assertIn("RTSP_AUDIO=aac", system.read_text().splitlines())
            self.assertIn("USERNAME=other", system.read_text().splitlines())
            self.assertFalse(sd_config.exists())
            self.assertEqual(system.stat().st_mode & 0o777, 0o600)

    def test_service_dispatch_and_secret_handling(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            (root / "bin").mkdir()
            (root / "etc").mkdir()
            (root / "model_suffix").write_text("y203c\n")
            service = (HACK / "script/service.sh").read_text().replace("/home/yi-hack", work)
            args = root / "args"
            credentials = root / "credentials"
            for name in ("h264grabber_h", "h264grabber_l", "rRTSPServer"):
                stub = root / "bin" / name
                body = f"""#!/bin/sh
[ -z "${{RRTSP_PWD+x}}" ] || exit 1
printf '%s\n' "$@" > '{args}'
cat > '{credentials}'
""" if name == "rRTSPServer" else "#!/bin/sh\nexit 0\n"
                stub.write_text(body)
                stub.chmod(0o700)
            base = {
                "RTSP": "yes", "RTSP_ALT": "standard", "USERNAME": "viewer",
                "PASSWORD": "synthetic-secret", "RTSP_STREAM": "high",
                "RTSP_AUDIO": "aac", "RTSP_PORT": "554", "RTSP_AUDIO_NR_LEVEL": "0",
            }
            def invoke(name, **changes):
                entries = dict(base, **changes)
                (root / "etc/system.conf").write_text(
                    "".join(f"{key}={value}\n" for key, value in entries.items())
                )
                return subprocess.run(
                    ["sh", "-x", "-c", service + "\nwait", "fixture", name, "start"],
                    env=dict(os.environ, RRTSP_PWD="ambient-secret"), capture_output=True, timeout=5,
                )

            for key, value in (("RTSP", "no"), ("RTSP_ALT", "go2rtc"), ("USERNAME", ""),
                               ("PASSWORD", ""), ("PASSWORD", "x" * 65), ("PASSWORD", "bad value"),
                               ("RTSP_PORT", "65536"), ("RTSP_PORT", "8554"),
                               ("RTSP_PORT", ""), ("RTSP_PORT", "554\nRTSP_PORT=554"),
                               ("RTSP_AUDIO", "invalid"),
                               ("PASSWORD", "secret\nPASSWORD=duplicate")):
                with self.subTest(key=key, value=value):
                    result = invoke("rtsp", **{key: value})
                    self.assertNotEqual(result.returncode, 0)
                    self.assertFalse(args.exists())
            for name in ("httpd", "cgi", "ftpd", "telnetd", "sshd", "onvif", "wsdd", "mqtt", "all"):
                self.assertNotEqual(invoke(name).returncode, 0)
                self.assertFalse(args.exists())
            for audio in ("aac", "no"):
                result = invoke("rtsp", RTSP_AUDIO=audio)
                self.assertEqual(result.returncode, 0)
                self.assertNotIn(b"synthetic-secret", result.stderr)
                self.assertNotIn(b"ambient-secret", result.stderr)
                self.assertEqual(args.read_text().splitlines(), [
                    "-r", "high", "-c", "h264", "-C", "h264", "-a", audio,
                    "-p", "554", "-n", "0", "--auth-stdin",
                ])
                self.assertEqual(credentials.read_text().splitlines(), ["viewer", "synthetic-secret"])

    def test_stock_hooks_removed_and_unexpected_stock_fails(self):
        spec = importlib.util.spec_from_file_location("stock_init", ROOT / "scripts/local-stock-init.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        stock = (
            "\tcheckdisk\n\tmount -t vfat disk /tmp/sd\n"
            "\n#\trm /etc/resolv.conf\n"
            "if [ -f /home/home_y203cm ]; then\n"
            "  update /tmp/sd/home_y203cm\nfi\n"
            "if [ -f /home/app/rsa_pub_dec ]; then\nfi\n"
            "\t/home/app/script/factory_test.sh\n"
            "\tifconfig wlan0 up\n\t./watch_process &\n"
        )
        result = module.local_stock_init(stock)
        self.assertNotIn("home_y203cm", result)
        self.assertNotIn("factory_test.sh", result)
        self.assertNotIn("watch_process", result)
        self.assertIn("/home/app/script/mount_sd.sh || exit 1", result)
        mount = (HACK / "script/mount_local_sd.sh").read_text()
        self.assertIn("-o noexec,nodev,nosuid,umask=077", mount)
        self.assertIn("tmpfs /tmp/sd/Factory", mount)
        self.assertNotIn("checkdisk", result)
        with self.assertRaises(ValueError):
            module.local_stock_init(stock.replace("ifconfig wlan0 up", "unexpected"))

    def test_tested_source_matches_committed_overlay(self):
        spec = importlib.util.spec_from_file_location("fw008", ROOT / "ci/fw008/manual-build.py")
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            def git(*args):
                subprocess.run(["git", "-C", work, *args], check=True, capture_output=True)
            git("init")
            git("config", "user.name", "FW-002 fixture")
            git("config", "user.email", "fixture@example.invalid")
            git("config", "commit.gpgsign", "false")
            (root / ".gitignore").write_text("*.tmp\n")
            files = [root / "src/rRTSPServer/server.cpp", root / "src/static/system.sh",
                     root / "scripts/pack_fw.sh", root / "scripts/local-stock-init.py"]
            for path in files:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("committed\n")
            git("add", ".")
            git("commit", "-m", "fixture")
            module.require_pristine_local_profile(root)
            for path in files:
                path.write_text("dirty\n")
                with self.assertRaises(module.Blocked):
                    module.require_pristine_local_profile(root)
                git("restore", str(path.relative_to(root)))
            extra = root / "src/static/extra.tmp"
            extra.write_text("ignored\n")
            with self.assertRaises(module.Blocked):
                module.require_pristine_local_profile(root)
            extra.unlink()
            module.require_pristine_local_profile(root)

    def test_server_requires_authentication_and_native_tcp(self):
        source = (ROOT / "src/rRTSPServer/src/rRTSPServer.cpp").read_text()
        self.assertLess(source.index("!authStdin || !readCredential(user) || !readCredential(pwd)"),
                        source.index("RTSPServer::createNew"))
        self.assertIn("authDB->addUserRecord(user, pwd)", source)
        patch = (ROOT / "src/rRTSPServer/local-rtsp.patch").read_text().splitlines()
        added = "\n".join(line[1:] for line in patch if line.startswith("+"))
        self.assertIn("authenticationOK(cmdName, urlSuffix", added)
        self.assertIn("streamingMode != RTP_TCP", added)
        self.assertNotIn("parseHTTPRequestString", added)
        self.assertNotIn("playAfterSetup", added)
        self.assertLess(added.index('handleCmd_unsupportedTransport()'), added.index('deleteStream(fOurSessionId, token)'))
        self.assertIn('token = NULL;', added)
        self.assertIn('fCurrentCSeq = strDup(cseq);', added)
        self.assertIn('clearServerRequestAlternativeByteHandler(envir(), socketNum);', added)
        self.assertIn('if (!areInRecursiveCall)', added)

    def test_packed_cgi_updater_only_returns_forbidden(self):
        packer = (ROOT / 'scripts/pack_fw.sh').read_text()
        start = packer.index("\n#!/bin/sh\n", packer.index('<<\'FW002_CGI_DISABLED\''))
        end = packer.index('\nFW002_CGI_DISABLED', start)
        updater = packer[start:end]
        for operation in ('get=info', 'get=upgrade'):
            with self.subTest(operation=operation):
                result = subprocess.run(['sh', '-x', '-c', updater],
                                        env=dict(os.environ, QUERY_STRING=operation), capture_output=True)
                self.assertEqual(result.returncode, 1)
                self.assertTrue(result.stdout.startswith(b'Status: 403 Forbidden\r\n'))
                self.assertNotRegex(result.stderr.decode(), r'(?m)^\+ (wget|tar|mv|cp|reboot)\b')


if __name__ == "__main__":
    unittest.main()
