#!/usr/bin/env python3
"""Rebuild the kinboard TOS packages deterministically into dist/."""
import gzip, hashlib, io, json, re, tarfile
from pathlib import Path
ROOT = Path(__file__).resolve().parent
KEY = 'kinboard'; APP_ID = 'kinboard-fe2131art'; VERSION = '0.6.0'
HOST_PORT = 19541; PUBLISHER = 'fe2131-art'
HELP_URL = 'https://github.com/raymondoooo/kinboard'; OFFICIAL_URL = 'https://github.com/raymondoooo/kinboard'
CATEGORY = 'Utilities'
PLATFORMS = ("x86_64", "aarch64")
DISCLOSURE = " Privacy policy: this package stores all application data only in its TOS data folder on this NAS. The packager collects no personal data. Retention period: data is retained only until the user deletes it in the application or uninstalls with data deletion; nothing is retained by the packager. User rights: users can access, correct and delete all of their data at any time through the application and the NAS file manager. Deletion channel: delete the data in the application, remove the app data folder in the NAS file manager, or uninstall with data deletion. Third-party sharing: no data is shared with third parties except as stated in the third-party API disclosure below, and the data actually sent at runtime is limited to what that disclosure states. Security measures: keep the NAS and this application updated, protect the NAS account with a strong password, and use the application on a trusted network as described above. Privacy policy URL: https://github.com/fe2131-art/tos-kinboard#privacy-policy Licence: packaged unmodified from the official upstream Docker image under the AGPL-3.0 licence; the full licence text and attribution are in the public source repository https://github.com/fe2131-art/tos-kinboard (upstream-LICENSE.txt) and all trademarks belong to their owners. Third-party API disclosure: (1) iCal feed subscriptions: only when the household adds a feed URL in Settings, the server downloads that calendar with GET (Accept: text/calendar, User-Agent: Kinboard); the only data sent is the feed URL itself, and downloads are capped at 10 MB per feed by default (FEED_MAX_MB). No feed is configured in this package, so no feed is downloaded until the owner adds one. (2) One-time .ics import: only when the household imports from a URL, the server fetches that URL once; importing from an uploaded .ics file sends nothing. (3) Outbound .ics feed and view-only share links: the server serves the household's own events to whoever holds the link; the server itself sends nothing out, the subscriber's own calendar app fetches from this NAS. (4) Webhook notifications: only when the owner sets WEBHOOK_URL and WEBHOOK_TYPE (ntfy, Discord, Slack, Home Assistant or any JSON endpoint); the server then sends event notifications (daily digest, event reminders, new-event pings) to that endpoint, containing only the event title and time - no passwords, tokens or personal data. No webhook is configured in this package, so nothing is sent until the owner sets one up; the destination host and region are whatever endpoint the owner enters. (5) Web push notifications: only when the household enables push per device in Settings; Kinboard generates its own push (VAPID) keys on first use and stores them in the database, and sends only the event title and time to the push service of the registered device (Apple, Google or Microsoft push services). Push requires HTTPS, so it only works behind a reverse proxy with TLS; on a bare LAN address it stays off. (6) Weather: shown only if the household sets a weather ZIP in Settings; the ZIP is resolved to coordinates once through the free Zippopotam.us API (https://api.zippopotam.us) and the result is cached in the database, and the forecast itself is fetched straight from the free Open-Meteo API (https://api.open-meteo.com) by the household's browser, with no API key; only the ZIP and the coordinates are sent. (7) Support button: the in-app 'Support Kinboard' button links to the project's Ko-fi page (https://ko-fi.com/raymondoooo; DONATE_URL, empty value hides it); clicking it is a plain link, no data is sent by the app. (8) No update check, telemetry, analytics, crash reporting, advertising or external fonts exist in the server source (confirmed by source check of v0.6.0). The server makes no other external calls: its only fetch sites are the iCal fetcher, the webhook sender and the geocoder. This package is not affiliated with or endorsed by the Kinboard project."
def config_ini(platform):
    cfg = {"id": APP_ID, "icon": f"/images/icons/{APP_ID}.svg",
        "publisher": PUBLISHER, "path": "http://${ip}:%d" % HOST_PORT,
        "exec": True, "open_path": True, "resize": True, "maxmin": True,
        "width": 0, "height": 0, "help": HELP_URL, "version": VERSION,
        "beta": False, "low_version": "TOS7.0", "category": [CATEGORY],
        "depend": ["DockerEngine"], "relation": ["docker", "DockerEngine"],
        "platform": platform, "official": OFFICIAL_URL,
        "application_type": "docker", "system_id": "", "package": "",
        "compose_project": APP_ID, "user": APP_ID,
        "allow_open_in_mobile": False}
    return json.dumps(cfg, indent=2, ensure_ascii=False) + "\n"
def inject(lang):
    block = DISCLOSURE.replace('"', "'")
    out = []
    for line in lang.splitlines():
        m = re.match(r'^(\s*descript\s*=\s*")(.*)("\s*)$', line)
        if m and "Privacy policy:" not in m.group(2):
            line = m.group(1) + m.group(2) + block + m.group(3)
        else:
            m2 = re.match(r"^(\s*descript\s*=\s*)(\S.*)$", line)
            if m2 and "Privacy policy:" not in m2.group(2):
                line = m2.group(1) + m2.group(2) + block
        out.append(line)
    return "\n".join(out) + ("\n" if lang.endswith("\n") else "")
def render_files(platform):
    src = ROOT / "src" / KEY
    lang = (src / f"{KEY}.lang").read_text(encoding="utf-8")
    assert "__PUBLISHER__" in lang
    lang = inject(lang).replace("__PUBLISHER__", PUBLISHER)
    compose = (src / "docker-compose.yml").read_text(encoding="utf-8")
    assert "__APP_ID__" in compose
    compose = compose.replace("__APP_ID__", APP_ID)
    icon = (src / f"{KEY}.svg").read_bytes()
    return {"config.ini": config_ini(platform), f"{APP_ID}.lang": lang,
            f"{APP_ID}.svg": icon, "docker-compose.yml": compose}
def write_tar(tar_path, files):
    with open(tar_path, "wb") as raw:
        with gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz:
            with tarfile.open(fileobj=gz, mode="w") as tar:
                for name in sorted(files):
                    data = files[name]
                    if isinstance(data, str):
                        data = data.encode("utf-8")
                    info = tarfile.TarInfo(name)
                    info.size = len(data); info.mtime = 0
                    info.uid = info.gid = 0
                    info.uname = info.gname = ""; info.mode = 0o644
                    tar.addfile(info, io.BytesIO(data))
def main():
    for platform in PLATFORMS:
        out = ROOT / "dist" / platform
        out.mkdir(parents=True, exist_ok=True)
        tar_path = out / f"{KEY}_{platform}.tar.gz"
        write_tar(tar_path, render_files(platform))
        print(tar_path, hashlib.sha256(tar_path.read_bytes()).hexdigest())
if __name__ == "__main__":
    main()
