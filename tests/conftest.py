"""opens the diary in a phone sized browser with a clock i can set, and writes test_sheet.csv at the end."""
import csv
import functools
import http.server
import os
import re
import threading
from pathlib import Path

import pytest
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).parent.parent
RESULTS = {}


@pytest.fixture(scope="session")
def address():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *_):
            pass
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/"
    server.shutdown()


@pytest.fixture(scope="session")
def browser():
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=os.environ.get("CHROME") or None)
        yield b
        b.close()


class Diary:
    """the things a patient does, so the tests read like instructions."""

    def __init__(self, browser, address, zone="Europe/London"):
        self.context = browser.new_context(viewport={"width": 390, "height": 800}, has_touch=True, timezone_id=zone, locale="en-GB")
        self.page, self.address = self.context.new_page(), address
        self.requests = []
        self.page.on("request", lambda r: self.requests.append(r.url))
        self.page.clock.install()

    def at(self, when):
        self.page.clock.set_fixed_time(when)
        self.page.goto(self.address)
        return self

    def open(self):
        self.page.get_by_role("button", name=re.compile("Fill in")).tap()
        return self

    def pick(self, question, value):
        self.page.get_by_role("group", name=question).get_by_label(str(value), exact=True).check(force=True)
        return self

    def fill(self, itching=3, sleep=7, patch="Yes", time="08:30", breathing="No"):
        self.pick("How bad was the itching", itching).pick("How well did you sleep", sleep).pick("Did you put on", patch)
        if patch == "Yes" and time:
            self.page.get_by_label("What time did you put it on?").fill(time)
        return self.pick("Do you have trouble breathing", breathing)

    def check(self):
        self.page.get_by_role("button", name="Check my answers").tap()
        return self

    def send(self):
        self.page.get_by_role("button", name="Yes, send it").tap()
        return self

    def evening(self, when, **answers):
        return self.at(when).open().fill(**answers).check().send()

    def sees(self, text):
        return self.page.get_by_text(text).first.is_visible()

    def entries(self):
        return self.page.evaluate("JSON.parse(localStorage.getItem('diary.entries') || '[]')")


@pytest.fixture
def diary(browser, address):
    d = Diary(browser, address)
    yield d
    d.context.close()


@pytest.fixture
def diary_in(browser, address):
    made = []

    def make(zone):
        made.append(Diary(browser, address, zone))
        return made[-1]
    yield make
    for d in made:
        d.context.close()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item):
    result = (yield).get_result()
    if result.when == "call" or result.failed:
        RESULTS[item.nodeid] = (item.function.__doc__, item.name, result.outcome)


def pytest_sessionfinish():
    rows = []
    for doc, name, outcome in RESULTS.values():
        number, needs, what = re.match(r"(T\d+) (R[\d, R]+)\. (.+)", doc).groups()
        case = re.search(r"\[(.+)\]", name)
        rows.append([number, needs, what + (f" ({case[1]})" if case else ""), "pass" if outcome == "passed" else "FAIL"])
    if len({r[0] for r in rows}) < 30:
        return  # only part of the tests ran, so leave the sheet alone
    with open(ROOT / "test_sheet.csv", "w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["test", "requirement", "what was checked", "result"])
        writer.writerows(rows)
