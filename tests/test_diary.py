import csv
import re

import pytest

NIGHT = "2027-02-10T19:00:00"
NEXT_MORNING = "2027-02-11T09:00:00"
NEXT_NIGHT = "2027-02-11T19:00:00"


def test_itching_scale(diary):
    """T01 R1. The itching scale has 0 to 10 and nothing else"""
    diary.at(NIGHT).open()
    boxes = diary.page.get_by_role("group", name="How bad was the itching").get_by_role("radio")
    assert [b.get_attribute("value") for b in boxes.all()] == [str(n) for n in range(11)]


@pytest.mark.parametrize("bad", [11, -1, 7.5, "\"7\"", "null"])
def test_a_score_that_cannot_be_real(diary, bad):
    """T02 R1. A saved draft with an impossible score is not accepted"""
    diary.at(NIGHT).open().fill()
    diary.page.evaluate(f"d => {{ const a = JSON.parse(localStorage.getItem('diary.draft')); a.itching = {bad}; localStorage.setItem('diary.draft', JSON.stringify(a)); }}")
    diary.at(NIGHT).open().check()
    assert diary.sees("Please answer this one") and not diary.sees("Is this right?")


def test_zero_counts_as_an_answer(diary):
    """T03 R1, R6. Zero itching is an answer and does not look like a blank"""
    diary.evening(NIGHT, itching=0)
    assert diary.entries()[0]["itching"] == 0


def test_sleep_scale(diary):
    """T04 R2. The sleep scale has 0 to 10 and nothing else"""
    diary.at(NIGHT).open()
    assert diary.page.get_by_role("group", name="How well did you sleep").get_by_role("radio").count() == 11


def test_patch_time_shows(diary):
    """T05 R3. The time question only shows after Yes"""
    diary.at(NIGHT).open()
    time = diary.page.get_by_label("What time did you put it on?")
    assert not time.is_visible()
    diary.pick("Did you put on", "Yes")
    assert time.is_visible()


def test_why_missed(diary):
    """T06 R4. Saying No asks what stopped them, and hides the time"""
    diary.at(NIGHT).open().pick("Did you put on", "No")
    assert diary.sees("What stopped you?") and not diary.sees("What time did you put it on?")


def test_changed_mind_about_patch(diary):
    """T07 R3, R4. Changing Yes to No drops the time that was typed"""
    diary.at(NIGHT).open().fill().pick("Did you put on", "No").pick("What stopped you?", "I forgot").check().send()
    assert "patchTime" not in diary.entries()[0]


@pytest.mark.parametrize("before, now, asks", [(3, 5, True), (3, 4, False), (3, 3, False), (6, 2, False), (0, 2, True)])
def test_worse(diary, before, now, asks):
    """T08 R5. The extra question shows at 2 points worse and not before"""
    diary.evening(NIGHT, itching=before).at(NEXT_NIGHT).open().pick("How bad was the itching", now)
    assert diary.sees("It is worse than last time") == asks


def test_first_night_has_nothing_to_compare(diary):
    """T09 R5. The first entry never gets the extra question"""
    diary.at(NIGHT).open().pick("How bad was the itching", 10)
    assert not diary.sees("It is worse than last time")


def test_worse_after_a_missed_night(diary):
    """T10 R5. After a missed night it compares with the last entry there is"""
    diary.evening(NIGHT, itching=2).at("2027-02-13T19:00:00").open().pick("How bad was the itching", 5)
    assert diary.sees("It is worse than last time")


@pytest.mark.parametrize("gap", ["How bad was the itching", "How well did you sleep", "Did you put on", "Do you have trouble breathing"])
def test_gaps(diary, gap):
    """T11 R6. Leaving a question out stops it and points at that question"""
    diary.at(NIGHT).open()
    for q, v in [("How bad was the itching", 3), ("How well did you sleep", 7), ("Did you put on", "No"), ("Do you have trouble breathing", "No")]:
        if q != gap:
            diary.pick(q, v)
    if gap != "Did you put on":
        diary.pick("What stopped you?", "I forgot")
    diary.check()
    assert diary.page.get_by_text("Please answer this one").count() == 1
    assert diary.page.get_by_role("group", name=gap).get_by_text("Please answer this one").is_visible()


def test_spaces_are_not_an_answer(diary):
    """T12 R6. Typing only spaces does not count"""
    diary.evening(NIGHT, itching=1).at(NEXT_NIGHT).open().fill(itching=6)
    diary.page.get_by_label("It is worse than last time").fill("    ")
    assert diary.check().sees("Please answer this one")


@pytest.mark.parametrize("when, open_now", [("2027-02-10T17:59:59", False), ("2027-02-10T18:00:00", True), ("2027-02-10T23:59:59", True)])
def test_opening_time(diary, when, open_now):
    """T13 R7. It opens at 6 in the evening"""
    diary.evening("2027-02-09T19:00:00").at(when)
    assert diary.sees("Fill in tonight's diary") == open_now


def test_once_a_day(diary):
    """T14 R7. A second entry for the same evening is not offered"""
    diary.evening(NIGHT).at("2027-02-10T21:00:00")
    assert diary.sees("Nothing to fill in right now")


@pytest.mark.parametrize("when, allowed", [("2027-02-11T00:00:00", True), ("2027-02-11T11:59:59", True), ("2027-02-11T12:00:00", False)])
def test_late(diary, when, allowed):
    """T15 R8. Last night can be filled in until noon and not after"""
    assert diary.at(when).sees("Fill in last night's diary") == allowed


def test_late_is_marked(diary):
    """T16 R8, R11. A late entry says so and belongs to the night before"""
    diary.evening(NEXT_MORNING)
    assert (diary.entries()[0]["late"], diary.entries()[0]["day"]) == (True, "2027-02-10")


def test_started_before_noon_sent_after(diary):
    """T17 R8. Starting at 11.50 and sending at 12.05 is refused, and the patient is told"""
    diary.at("2027-02-11T11:50:00").open().fill().check()
    diary.page.clock.set_fixed_time("2027-02-11T12:05:00")
    diary.send()
    assert diary.sees("That diary has closed") and diary.entries() == []


def test_started_before_midnight_sent_after(diary):
    """T18 R8, R11. Starting before midnight and sending after counts as late, for the right day"""
    diary.at("2027-02-10T23:58:00").open().fill().check()
    diary.page.clock.set_fixed_time("2027-02-11T00:03:00")
    diary.send()
    assert (diary.entries()[0]["day"], diary.entries()[0]["late"]) == ("2027-02-10", True)


def test_shown_back(diary):
    """T19 R9. Every answer is shown before it is sent"""
    diary.at(NIGHT).open().fill(itching=4, sleep=9, time="07:15").check()
    assert diary.page.locator("dd").all_inner_texts() == ["4", "9", "Yes", "07:15", "No"]


def test_go_back_and_change(diary):
    """T20 R9. Going back keeps the answers and lets one be changed"""
    diary.at(NIGHT).open().fill(itching=4).check()
    diary.page.get_by_role("button", name="Change something").tap()
    diary.pick("How bad was the itching", 5).check().send()
    assert (diary.entries()[0]["itching"], diary.entries()[0]["sleep"]) == (5, 7)


def test_sent_is_locked(diary):
    """T21 R10. Nothing on the page can open a sent entry again"""
    diary.evening(NIGHT)
    assert [b.inner_text() for b in diary.page.get_by_role("button").all()] == ["Save a copy for the trial team"]


def test_two_taps_send_once(diary):
    """T22 R7, R10. Tapping send twice quickly sends one entry"""
    diary.at(NIGHT).open().fill().check()
    diary.page.evaluate("() => { const b = [...document.querySelectorAll('button')].find(b => b.textContent.startsWith('Yes')); b.click(); b.click(); }")
    assert len(diary.entries()) == 1


def test_two_tabs(diary):
    """T23 R7. The same evening open in two tabs still sends one entry"""
    diary.at(NIGHT).open().fill().check()
    other = diary.context.new_page()
    other.clock.install()
    other.clock.set_fixed_time(NIGHT)
    other.goto(diary.address)
    other.get_by_role("button", name=re.compile("Fill in")).tap()
    other.get_by_role("button", name="Check my answers").tap()
    other.get_by_role("button", name="Yes, send it").tap()
    diary.send()
    assert len(diary.entries()) == 1


def test_times_are_exact(diary):
    """T24 R11. The sent time is saved to the second"""
    diary.evening("2027-02-10T19:04:09")
    assert diary.entries()[0]["sent"] == "2027-02-10T19:04:09.000Z"


@pytest.mark.parametrize("zone", ["Africa/Lagos", "Pacific/Auckland", "America/Los_Angeles"])
def test_other_countries(diary_in, zone):
    """T25 R7, R11. The day is the patient's own day wherever they are"""
    diary = diary_in(zone)
    diary.at("2027-02-10T12:00:00Z")
    local = diary.page.evaluate("new Date().getHours()")
    diary.at(f"2027-02-10T{(19 - local + 12) % 24:02d}:00:00Z")
    today = diary.page.evaluate("new Date().toLocaleDateString('en-CA')")
    diary.open().fill().check().send()
    assert diary.entries()[0]["day"] == today


def test_clocks_change(diary):
    """T26 R8. The morning the clocks go forward still belongs to the night before"""
    diary.evening("2027-03-28T09:00:00")
    assert diary.entries()[0]["day"] == "2027-03-27"


@pytest.mark.parametrize("score, told", [(7, False), (8, True), (10, True)])
def test_ring_the_team(diary, score, told):
    """T27 R12. Itching of 8 or more says ring the trial team"""
    diary.at(NIGHT).open().fill(itching=score).check()
    assert diary.sees("They want to know about that tonight") == told


def test_ring_999(diary):
    """T28 R12. Trouble breathing says ring 999, before and after sending"""
    diary.at(NIGHT).open().fill(breathing="Yes")
    before = diary.sees("Ring 999 now")
    diary.check()
    checking = diary.sees("Ring 999 now")
    diary.send()
    assert (before, checking, diary.sees("Ring 999 now")) == (True, True, True)


def test_half_finished(diary):
    """T29 R13. Closing the page halfway keeps what was filled in"""
    diary.at(NIGHT).open().pick("How bad was the itching", 6)
    diary.at("2027-02-10T19:20:00").open()
    assert diary.page.get_by_role("group", name="How bad was the itching").get_by_label("6", exact=True).is_checked()


def test_old_draft(diary):
    """T30 R13. A half finished entry from Monday does not fill in Tuesday"""
    diary.at(NIGHT).open().pick("How bad was the itching", 6)
    diary.at(NEXT_NIGHT).open()
    assert diary.page.locator("input:checked").count() == 0


def test_keyboard_only(diary):
    """T31 R14. The whole diary can be done without touching the screen"""
    diary.at(NIGHT)
    press = diary.page.keyboard.press
    for key in ["Tab", "Enter"]:
        press(key)
    for keys in [["Tab", "Space"], ["Tab", "Space"], ["Tab", "Space"], ["Tab"]]:
        for key in keys:
            press(key)
    diary.page.keyboard.type("0830AM")  # some phones ask for am or pm
    while diary.page.evaluate("document.activeElement.name") != "breathing":
        press("Tab")
    for key in ["Space", "Tab", "Enter"]:
        press(key)
    assert diary.sees("Is this right?")


def test_names_for_a_screen_reader(diary):
    """T32 R14. Every field has a name a screen reader can say"""
    diary.at(NIGHT).open().pick("Did you put on", "Yes")
    unnamed = diary.page.evaluate("[...document.querySelectorAll('input,textarea')].filter(i => !i.labels.length || !i.labels[0].textContent.trim()).length")
    assert unnamed == 0 and diary.page.get_by_role("group").count() == 4


@pytest.mark.parametrize("width", [320, 390, 768])
def test_fits_the_phone(diary, width):
    """T33 R14. Nothing runs off the side, and the text is at least 18 pixels"""
    diary.page.set_viewport_size({"width": width, "height": 700})
    diary.at(NIGHT).open()
    assert diary.page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    assert diary.page.evaluate("Math.min(...[...document.querySelectorAll('p,label,legend,button,input:not([type=radio]),textarea')].map(e => parseFloat(getComputedStyle(e).fontSize)))") >= 18


def test_touch_targets(diary):
    """T34 R14. Every answer is at least 44 pixels in both directions"""
    diary.page.set_viewport_size({"width": 320, "height": 700})
    diary.at(NIGHT).open()
    sizes = diary.page.evaluate("[...document.querySelectorAll('fieldset:not([hidden]) label')].map(l => { const r = l.getBoundingClientRect(); return Math.min(r.width, r.height); })")
    assert min(sizes) >= 44


def test_spreadsheet(diary, tmp_path):
    """T35 R15. The spreadsheet holds every entry, even with commas, quotes and new lines in the text"""
    diary.evening(NIGHT, itching=1).at(NEXT_NIGHT).open().fill(itching=6)
    said = 'new soap, "sensitive" kind\nand hot weather'
    diary.page.get_by_label("It is worse than last time").fill(said)
    diary.check().send()
    with diary.page.expect_download() as got:
        diary.page.get_by_role("button", name="Save a copy").tap()
    got.value.save_as(tmp_path / "diary.csv")
    with open(tmp_path / "diary.csv", newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))
    assert [r["itching"] for r in rows] == ["1", "6"] and rows[1]["changed"] == said


def test_formula(diary, tmp_path):
    """T36 R15. Text that starts with = cannot run as a formula in a spreadsheet"""
    diary.evening(NIGHT, itching=1).at(NEXT_NIGHT).open().fill(itching=6)
    diary.page.get_by_label("It is worse than last time").fill("=1+1")
    diary.check().send()
    assert ",'=1+1," in diary.page.evaluate("spreadsheet()")


def test_text_is_only_text(diary):
    """T37 R9. Code typed into the box shows up as words and does not run"""
    diary.evening(NIGHT, itching=1).at(NEXT_NIGHT).open().fill(itching=6)
    diary.page.get_by_label("It is worse than last time").fill("<img src=x onerror=alert(1)>")
    diary.check()
    assert diary.sees("<img src=x onerror=alert(1)>") and diary.page.locator("main img").count() == 0


def test_nothing_leaves(diary):
    """T38 R16. Filling in a whole diary sends nothing anywhere"""
    diary.evening(NIGHT)
    assert all(url.startswith((diary.address, "blob:")) for url in diary.requests)


def test_practice_link(diary):
    """T39 R7. The practice link opens the diary in the afternoon, and an ordinary visit does not"""
    diary.at("2027-02-10T14:00:00")
    assert not diary.page.get_by_role("button").count()
    diary.page.get_by_role("link", name="Pretend it is 7").tap()
    diary.page.wait_for_url("**/?evening")
    assert diary.sees("Fill in tonight's diary")
