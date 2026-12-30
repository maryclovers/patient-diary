# Bugs I found, and what I did

The first full run failed 7 of 59 checks. 2 of those were the diary's fault and 5 were mine for writing the test wrong, and I kept both kinds in here because a trial team would want to see both.

| No. | What happened | Found by | How bad | Fix |
|---|---|---|---|---|
| B1 | Somebody who said they had trouble breathing was not told to ring 999 until they had answered everything else and pressed the button | T28 | Serious. This one could have hurt somebody | The warning now shows straight under the question, the second they tap Yes |
| B2 | On a very narrow phone the number boxes were 41 pixels wide, and my own rule is 44 | T34 | Small, but these are sore, older hands | The boxes wrap onto another line and keep their size |
| B3 | Opening the form left a screen reader sitting nowhere, because the button that opened it had gone | Reading the keyboard path by hand after T31 failed | Medium | It now lands on the heading |
| B4 | A visitor who opened the link in the afternoon found the diary shut, with nothing to look at | Trying it myself | Only matters for this practice version | There is a link that pretends it is 7 in the evening |

## Tests I got wrong

| Test | What was wrong with it |
|---|---|
| T31 | It typed 0830 and never said am or pm, and the browser was waiting for that |
| T32 | It counted 5 groups of answers and there are only 4 on the screen at that point |
| T33, 3 sizes | It measured the text inside the hidden round buttons, which nobody can see |
