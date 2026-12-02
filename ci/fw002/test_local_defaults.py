"""Static first-stage checks; not firmware or hardware acceptance."""
from pathlib import Path
import re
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


if __name__ == "__main__":
    unittest.main()
