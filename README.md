# Evening diary for a trial

In a lot of trials the patient fills in a diary at home every evening, how bad was the itching, did you sleep, did you put the patch on. It sounds simple, and then somebody types 11 out of 10, or fills in Monday on Wednesday, or tells the form they cannot breathe and the form just says thank you. So I wrote down what the diary has to do, built it, and then tested it like a trial team would before a real patient ever touches it.

[Try it here](https://maryclovers.github.io/patient-diary/?evening). The trial is made up and nothing you type leaves your phone.

## The bug I am glad I found

There is a question that asks if you have trouble breathing or your face is swelling. If you say yes it tells you to ring 999. In my first version it did tell you, but only after you had answered everything else and pressed the button. Think about that. Somebody is having a reaction, and my form wants to know how they slept.

The test caught it, and now the warning shows the second they tap Yes. That is bug B1 in the [bug log](bug_log.md).

## What is in here

[requirements.md](requirements.md) has 16 things the diary must do, and I wrote those first. [test_sheet.csv](test_sheet.csv) has 60 checks from 39 tests, and each one says which requirement it belongs to, so you can start from any requirement and find what proves it. The [bug log](bug_log.md) has everything that went wrong, including the tests that I wrote badly. And there is a [one page guide](patient_guide.md) for the patient.

The tests run in a real browser at phone size, with a clock I can move. So I could check what happens when somebody starts at 11.50 and presses send at 12.05, or fills it in just after midnight, or the clocks go forward that night, or they are in Lagos and not in London. Those are the ones that go wrong in real life, because nobody thinks to sit there at midnight and try it.

## The decision I went back and forth on

What to do about a missed night. If you let people fill it in whenever they like, they fill in the whole week on Sunday from memory, and it looks perfect and means very little. If you are too strict, you lose a real answer because somebody fell asleep early. I went with 12 noon the next day, and it gets marked as late so whoever looks at the data can decide.

## What it is not

It is a practice version. Everything stays on the phone, so if the phone goes the diary goes with it, and there is no login. A real one needs a server, a record of every change, and proper validation before a patient uses it. No patient has tried this one either. I tested it with a browser, and a browser does not have sore hands.

## Run it

```bash
pip install -r requirements.txt
python -m playwright install chromium
python -m http.server          # then open localhost:8000/?evening
python -m pytest               # writes test_sheet.csv again
```

Built by Clovers Akitoye with AI-assisted development. The fonts are Besley and Atkinson Hyperlegible Next, both under the SIL Open Font License.
