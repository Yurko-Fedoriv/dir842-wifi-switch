#!/usr/bin/env python3
"""Minimal HNAP client for the DIR-842 B1 stock firmware.

usage: hnap.py get ACTION [Param=Value ...]   read-only SOAP call (Get* only)
       hnap.py page PATH                      fetch a web UI page as a logged-in user
Admin password comes from $DIR842_PASSWORD (default: blank).
"""
import hashlib, hmac, os, re, sys, time, urllib.request

BASE = os.environ.get("DIR842_URL", "http://192.168.168.2")
NS = "http://purenetworks.com/HNAP1/"


def mac(key, msg):
    return hmac.new(key.encode(), msg.encode(), hashlib.md5).hexdigest().upper()


def field(xml, name):
    m = re.search(f"<{name}>(.*?)</{name}>", xml, re.S)
    return m.group(1) if m else ""


class Hnap:
    def __init__(self):
        self.key, self.cookie = "withoutloginkey", None

    def call(self, action, body=""):
        soap = ('<?xml version="1.0" encoding="utf-8"?><soap:Envelope '
                'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" '
                'xmlns:xsd="http://www.w3.org/2001/XMLSchema" '
                'xmlns:soap="http://schemas.xmlsoap.org/soap/envelope/"><soap:Body>'
                f'<{action} xmlns="{NS}">{body}</{action}></soap:Body></soap:Envelope>')
        uri, now = f'"{NS}{action}"', str(int(time.time()) % 2000000000)
        return self.http("/HNAP1/", soap.encode(), {
            "Content-Type": "text/xml", "SOAPACTION": uri,
            "HNAP_AUTH": f"{mac(self.key, now + uri)} {now}"})

    def http(self, path, data=None, headers=None):
        req = urllib.request.Request(BASE + path, data, headers or {})
        if self.cookie:
            req.add_header("Cookie", f"uid={self.cookie}")
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.read().decode("utf-8", "replace")

    def login(self, password="", user="Admin"):
        tmpl = ("<Action>{}</Action><Username>" + user + "</Username>"
                "<LoginPassword>{}</LoginPassword><Captcha></Captcha>")
        r = self.call("Login", tmpl.format("request", ""))
        chal, self.cookie = field(r, "Challenge"), field(r, "Cookie")
        self.key = mac(field(r, "PublicKey") + password, chal)
        res = field(self.call("Login", tmpl.format("login", mac(self.key, chal))), "LoginResult")
        if res.lower() != "success":
            raise SystemExit(f"login failed: {res!r}")


def redact(xml):
    return re.sub(r"<(Key|Password|\w*Password|PIN)>[^<]+</\1>", r"<\1>[masked]</\1>", xml)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    cmd, target, *params = sys.argv[1:]
    h = Hnap()
    h.login(os.environ.get("DIR842_PASSWORD", ""))
    if cmd == "page":
        print(h.http(target))
    elif cmd == "get" and target.startswith("Get"):
        print(redact(h.call(target, "".join("<{0}>{1}</{0}>".format(*p.split("=", 1)) for p in params))))
    else:
        raise SystemExit("only Get* actions are allowed")
