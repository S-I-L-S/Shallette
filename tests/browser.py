#!/usr/bin/env python3
"""Exercise the real desktop UI and content process, using a throwaway profile."""
import argparse
import base64
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import threading
import time

class Page(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(b'<!doctype html><title>Shallette test</title><p>Gecko</p>')

    def log_message(self, *args):
        pass


def until(callback, timeout=45):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        result = callback()
        if result:
            return result
        time.sleep(0.15)
    raise TimeoutError(f"Timed out waiting for {callback}")


class Marionette:
    """Minimal local client. No driver or external test service required."""
    def __init__(self, connection):
        self.stream = connection.makefile("rwb", buffering=0)
        self.receive()
        self.call("WebDriver:NewSession", capabilities={"alwaysMatch": {}})

    def receive(self):
        length = b""
        while True:
            c = self.stream.read(1)
            if not c:
                raise EOFError("Marionette closed")
            if c == b":":
                break
            length += c
        data = bytearray()
        while len(data) < int(length):
            block = self.stream.read(int(length) - len(data))
            if not block:
                raise EOFError("incomplete frame")
            data.extend(block)
        return json.loads(data)

    def call(self, command, **params):
        msg = json.dumps([0, 1, command, params]).encode()
        self.stream.write(str(len(msg)).encode() + b":" + msg)
        _, _, error, result = self.receive()
        if error:
            raise AssertionError(error)
        return result

    def run(self, code, *args):
        result = self.call("WebDriver:ExecuteScript",
                           script="const $ = id=>document.getElementById(id);\n" + code,
                           args=list(args), newSandbox=True)
        return result["value"]

    def wait(self, expression):
        try:
            return until(lambda: self.run("return " + expression))
        except TimeoutError as error:
            raise TimeoutError(f"Timed out waiting for {expression}") from error

    def context(self, name):
        self.call("Marionette:SetContext", value=name)

    def screenshot(self, path):
        png = self.call("WebDriver:TakeScreenshot", full=False)["value"]
        Path(path).write_bytes(base64.b64decode(png))


@contextmanager
def session(exe, ini, profile):
    port = profile / "MarionetteActivePort"
    port.unlink(missing_ok=True)
    # Use a random local automation port and never the default profile.
    (profile / "user.js").write_text('user_pref("marionette.port", 0);\n'
                                     'user_pref("browser.startup.page", 3);\n'
                                     'user_pref("zen.welcome-screen.seen", true);\n'
                                     'user_pref("browser.shell.checkDefaultBrowser", false);\n',
                                     encoding="utf8")
    env = dict(os.environ, MOZ_REMOTE_ALLOW_SYSTEM_ACCESS="1")
    if sys.platform.startswith("haiku") or env.get("SHALLETTE_HEADED") == "1":
        # Haiku's Gecko widget backend requires the real app_server.
        env.pop("MOZ_HEADLESS", None)
    else:
        env.update(MOZ_HEADLESS="1", MOZ_HEADLESS_WIDTH="1440", MOZ_HEADLESS_HEIGHT="940")
    cmd = [str(exe)]
    if ini:
        cmd += ["-app", str(ini)]
    cmd += ["-profile", str(profile), "-no-remote", "-marionette"]
    proc = subprocess.Popen(cmd, env=env)
    try:
        def connect():
            if proc.poll() is not None:
                raise RuntimeError(f"XRE quit early ({proc.returncode})")
            try:
                return socket.create_connection(("127.0.0.1", int(port.read_text())), 60)
            except (OSError, ValueError):
                return None
        with until(connect, 90) as sock:
            driver = Marionette(sock)
            try:
                yield driver
            finally:
                driver.call("Marionette:Quit", flags=["eAttemptQuit"])
                driver.stream.close()
                proc.wait(timeout=30)
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()


def check_ui(d, native):
    d.context("chrome")
    d.wait("!!(window.gZenStartup?.isReady && window.gBrowser?.selectedBrowser)")
    app, version, chrome, workspace, vertical, backend, tabs = d.run("""
        const {ShalletteSession: store} = ChromeUtils.importESModule(
          "resource:///modules/zen/ZenSessionManager.sys.mjs"
        );
        const real = {entries:[{url:"https://test.invalid/"}]};
        const blank = {zenSyncId:"a", entries:[], _zenIsActiveTab:true};
        const tabs = store.collect([
          {isPrivate:true, tabs:[{...real,k:99}]},
          {tabs:[{...blank,k:0},{...real,k:1},{...real,zenSyncId:"a",k:2}]},
          {tabs:[{...real,k:3}]},
        ]);
        return [Services.appinfo.name, Services.appinfo.platformVersion,
          document.location.href, !!window.gZenWorkspaces,
          !!window.gZenVerticalTabsManager, store.backend, tabs.map(t => t.k)];
    """)
    assert app == "Shallette" and chrome == "chrome://browser/content/browser.xhtml"
    assert workspace and vertical and tabs == [2, 1, 3], (workspace, vertical, tabs)
    assert backend == ("rust" if native else "javascript"), backend
    print(f"PASS {app} · Gecko {version} · workspaces · vertical tabs · {backend}", flush=True)


def verify(d, site, restart, native):
    check_ui(d, native)
    if restart:
        d.wait("""Array.from(window.gBrowser.tabs).some(
          t => t.pinned && t.linkedBrowser.currentURI.spec === %s)""" % json.dumps(site))
        print("PASS pinned tab restored after restart", flush=True)
        return
    d.context("content")
    d.call("WebDriver:Navigate", url="about:preferences")
    d.wait("document.readyState === 'complete' && !!document.title")
    d.wait("!!document.querySelector('moz-page-nav')?.shadowRoot")
    assert d.run("return !document.querySelector('moz-page-nav').shadowRoot.querySelector('.logo')")
    d.context("chrome")
    if os.getenv("SHALLETTE_SCREENSHOT"):
        d.screenshot(os.environ["SHALLETTE_SCREENSHOT"])
    print("PASS settings without badge", flush=True)
    d.context("content")
    d.call("WebDriver:Navigate", url=site)
    d.wait("document.title === 'Shallette test'")
    assert d.run("return document.querySelector('p').textContent") == "Gecko"
    d.context("chrome")
    d.wait("window.gBrowser.selectedBrowser.contentTitle === 'Shallette test'")
    assert d.run("return window.gBrowser.selectedBrowser.currentURI.spec") == site
    # The initial placeholder intentionally carries the empty-tab flag.
    # A user opens a real tab before pinning it.
    d.run("window.gBrowser.selectedTab = window.gBrowser.addTrustedTab(arguments[0])", site)
    d.wait("window.gBrowser.selectedBrowser.contentTitle === 'Shallette test'")
    d.run("window.gBrowser.pinTab(window.gBrowser.selectedTab)")
    d.wait("window.gBrowser.selectedTab.pinned")
    print("PASS HTTP content, navigation and pinning", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="Preview directory or native browser executable")
    parser.add_argument("--once", action="store_true", help="Only test the first launch")
    args = parser.parse_args()
    root = args.path.resolve()
    if root.is_dir():
        runtime = root / ("runtime" if (root / "runtime").is_dir() else "lib")
        exe = runtime / ("zen.exe" if (runtime / "zen.exe").is_file() else "shallette-bin")
        ini = runtime / "browser/application.ini"
    else:
        exe, ini = root, None
    with tempfile.TemporaryDirectory() as tmp, HTTPServer(("127.0.0.1", 0), Page) as server:
        profile = Path(tmp)
        site = f"http://127.0.0.1:{server.server_port}/"
        threading.Thread(target=server.serve_forever, daemon=True).start()
        try:
            with session(exe, ini, profile) as driver:
                verify(driver, site, False, ini is None)
            if not args.once:
                with session(exe, ini, profile) as driver:
                    verify(driver, site, True, ini is None)
        finally:
            server.shutdown()


if __name__ == "__main__":
    main()
