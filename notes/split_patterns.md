# What each pattern would suggest (written before the bands were counted)

Written on 23 December 2026, before `analysis.py` counted players by rounds. The dataset is
public and widely analysed, so this is not a pre-registration. It only stops us choosing the
story after seeing which band looks odd.

**The gap:** gate 30 has 789 fewer players than gate 40. We assume the plan was 50/50.

**The clue:** a player with fewer than 30 rounds is very unlikely to have met either gate, so
up to that point both groups had the same game. Rounds are not levels: a player can replay a
level many times. The file has no level data, so this is our assumption, and this is a clue
and not a test of the cause.

**Bands:** 0 rounds, 1 to 9, 10 to 29, and 30 or more. Player counts only. One chi-square test
of whether the mix of bands differs between the groups. No band is tested on its own.

| Pattern | What it would suggest | What it would not show |
|---|---|---|
| Gap already present below 30 rounds | The cause probably came before the gate: how players were assigned or logged | Which of the two, or whether the missing players differ from the rest |
| Gap only at 30 rounds or more | Something linked to the gate, or to heavy play | That the gate itself removed players |
| Gap below 30 and at 30 or more, at a similar % | One cause acting on everyone alike from the start, or chance | That the groups are the same type of player |
| Gap concentrated in one band below 30 | A fault tied to one kind of player, such as those who never opened the game | What the fault was. More worrying, because the groups could then differ in type |

**The mix test:** a small p-value would mean the groups hold different mixes of light and heavy
players, which no head-count fix could repair. A large p-value would mean only that this test
did not see a different mix. It would not show the mixes are the same.
