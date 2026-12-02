"""Static first-stage checks; not firmware or hardware acceptance."""
from pathlib import Path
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
    "HTTPD": "no",
    "TELNETD": "no",
    "SSHD": "no",
    "FTPD": "no",
    "MDNSD": "no",
    "DISABLE_CLOUD": "yes",
    "REC_WITHOUT_CLOUD": "yes",
    "RTSP": "no",
    "SPEAKER_AUDIO": "no",
    "SNAPSHOT": "no",
    "ONVIF": "no",
    "ONVIF_WSDD": "no",
    "NTPD": "no",
    "NTP_SERVER": "",
    "MQTT": "no"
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

    def test_motion_recording_default_preserved(self):
        camera = (HACK / "etc/camera.conf").read_text()
        self.assertIn("SAVE_VIDEO_ON_MOTION=yes", camera.splitlines())

    def test_legacy_config_normalization(self):
        with tempfile.TemporaryDirectory() as work:
            etc = Path(work)
            script = (HACK / "script/check_conf.sh").read_text()
            script = script.replace("/home/yi-hack/etc/", str(etc) + "/")
            (etc / "system.conf").write_text(
                "HTTPD=yes\nHTTPD=yes\nDISABLE_CLOUD=no\nRTSP_ALT=go2rtc\n"
                "CRONTAB=legacy\nRTSP=yes\nUSERNAME=viewer\nPASSWORD=synthetic-secret\n"
            )
            subprocess.run(["sh", "-c", script], check=True)
            data = (etc / "system.conf").read_text()
            for item in ("HTTPD=no", "DISABLE_CLOUD=yes", "RTSP_ALT=standard",
                         "CRONTAB=", "RTSP=yes", "USERNAME=viewer",
                         "PASSWORD=synthetic-secret"):
                self.assertIn(item, data.splitlines())
            self.assertEqual(re.findall(r"^HTTPD=(.*)$", data, re.M), ["no"])
            self.assertEqual((etc / "system.conf").stat().st_mode & 0o777, 0o600)

    def test_rtsp_validation_without_launch(self):
        service = (HACK / "script/service.sh").read_text()
        function = "start_rtsp()\n" + service.split("start_rtsp()\n", 1)[1].split("\nstop_rtsp()", 1)[0]
        # Capture the daemon command using temporary executable stubs.
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            (root / "bin").mkdir()
            (root / "script").mkdir()
            for executable in ("h264grabber_h", "h264grabber_l", "rRTSPServer"):
                stub = root / "bin" / executable
                stub.write_text("#!/bin/sh\nprintf '%s\\n' \"$@\" > \"$0.args\"\n")
                stub.chmod(0o700)
            base = {
                "RTSP": "yes", "RTSP_ALT": "standard", "USERNAME": "viewer",
                "PASSWORD": "synthetic-secret", "RTSP_STREAM": "high",
                "RTSP_AUDIO": "aac", "RTSP_PORT": "554", "RTSP_AUDIO_NR_LEVEL": "0",
            }
            for key, value in (("RTSP", "no"), ("RTSP_ALT", "go2rtc"),
                               ("USERNAME", ""), ("PASSWORD", ""),
                               ("PASSWORD", "x" * 65), ("PASSWORD", "bad value"),
                               ("RTSP_PORT", "65536"), ("RTSP_AUDIO", "invalid")):
                config = dict(base, **{key: value})
                (root / "settings").write_text("".join(f"{k}={v}\n" for k, v in config.items()))
                script = (
                    f"YI_HACK_PREFIX='{root}'\nMODEL_SUFFIX=y203c\n"
                    f'get_config() {{ grep "^$1=" "{root}/settings" | cut -d= -f2-; }}\n'
                    "ps() { printf 'wd.sh\\n'; }\n" + function + "\nstart_rtsp\n"
                )
                result = subprocess.run(["sh", "-c", script], capture_output=True)
                self.assertNotEqual(result.returncode, 0, (key, value))
                self.assertFalse((root / "bin/rRTSPServer.args").exists())
            (root / "settings").write_text("".join(f"{k}={v}\n" for k, v in base.items()))
            subprocess.run(["sh", "-c", script + "\nwait"], check=True)
            args = (root / "bin/rRTSPServer.args").read_text().splitlines()
            self.assertEqual(args, ["-r", "high", "-c", "h264", "-C", "h264",
                                    "-a", "aac", "-p", "554", "-n", "0",
                                    "-u", "viewer", "-w", "synthetic-secret"])

    def test_service_dispatch_and_server_require_auth(self):
        service = (HACK / "script/service.sh").read_text()
        start = service.split('if [ "$ACTION" = start ]; then', 1)[1].split("init_config", 1)[0]
        self.assertIn('Service outside FW-002 local-only profile', start)
        self.assertNotIn("start_onvif", start)
        self.assertNotIn("mqttv4", start)
        cpp = (ROOT / "src/rRTSPServer/src/rRTSPServer.cpp").read_text()
        self.assertIn("RTSP authentication is required", cpp)
        self.assertIn("Invalid RTSP credentials", cpp)


if __name__ == "__main__":
    unittest.main()
