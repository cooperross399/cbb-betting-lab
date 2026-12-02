# How the card reaches Cooper, and the scars in the chain

**Zero email.** Cooper, 2026-08-28: *"i dont want emails anymore."* Nothing in
this chain sends one, and the two changes that stop them are both made, because
**one without the other does nothing**: the card comment mentions nobody, *and*
the repository subscription is set to ignored. An `@mention` overrides an
ignored subscription.

The chain has four links. Only the first is load-bearing; the rest are a reading
layer, and a routine that did not run is not the card failing.

```
  GitHub Actions              git ref                Claude Code cloud        regular Claude
  CBB Gameday Refresh  ──▶  card-feed branch  ──▶    CBB CARD RELAY     ──▶  chat scheduled task
  (fetch, price, freeze,     latest_card_comment.md   (copies, verbatim,      (reads the newest
   settle, publish)          latest_status.json        into Google Drive)      Drive file, presents)
                             forward_evidence.csv.gz
                             snapshots/
```

---

## Link 1 — the workflow, which is the only thing that matters

`.github/workflows/cbb-gameday-refresh.yml`, workflow name **`CBB Gameday
Refresh`**. Two slots, each a primary and a backup an hour apart, **landing at
fixed times**: 12:00 and 13:00 UTC for the `morning` slot (07:00/08:00 EST,
08:00/09:00 EDT), 20:00 and 21:00 UTC for the `evening` slot (15:00/16:00 EST,
16:00/17:00 EDT). GitHub fires this account's crons up to 7.4 hours late, so
each cron fires eight hours before its slot — 04:00, 05:00, 12:00 and 13:00
UTC — and the run waits for the slot (`scripts/wait_for_round.py`). The
reasoning is in `docs/card_cadence.md` and decision 61. Until 2026-09-29 the
crons were 07:00/08:00 and 14:00/15:00 UTC with no wait, and a card landed
anywhere in a seven-hour window; before 2026-09-25, 09:00/10:00 and
16:00/17:00.

**It needs no laptop and no terminal.** Never tell Cooper to open a terminal to
get a card.

---

## Link 2 — `card-feed`, an orphan branch

It shares no history with `main`, so a normal checkout does not contain it and
looking in the working tree always comes up empty. Every reader must:

```bash
git fetch origin card-feed
git show FETCH_HEAD:latest_status.json
git show FETCH_HEAD:latest_card_comment.md
```

The EPL routine's prompt shouts this because a live run *"fell through to a web
fetch and an unauthenticated clone that a private repo can only refuse. It read
as an access problem and was a branch problem."*

**`latest_status.json`:**

```json
{"date": "2027-01-12", "slate_date": "2027-01-12", "card_slot": "morning",
 "decision": "no-selections", "degraded": "false",
 "trigger": "schedule", "run_url": "https://github.com/..."}
```

`degraded` is the **string** `"true"` / `"false"` / `"unknown"`, and `"unknown"`
counts as degraded. `card_slot` exists because this lab publishes more than one
card a day and a single `date` cannot tell the morning card from the evening
refresh.

**Published with git plumbing only** — `hash-object`, `mktree`, `commit-tree`,
`push` — never a checkout and never `git add`. A `git add -A` on a working tree
holding a staged price file and a `.env` is how a credential reaches a ref.
`tests/test_workflows.py` pins every `git push` in every workflow to
`:refs/heads/card-feed`, because **GitHub cannot scope `contents: write` to a
ref and that test is the scope.**

### Two guards, and they are different

**Run-level, "already published?"** — gates the *backup* trigger. A manual
dispatch never skips; a degraded tip never satisfies it (that is exactly what
the backup exists for); and it fetches with an **authenticated** remote, because
on a private repo an unauthenticated fetch made the sibling's guard **fail
open** — it read "no card-feed branch yet", the backup never stood down, and
every game day fetched the slate twice and posted twice.

**Publish-level, the clobber guard** — skips publishing when all three hold: the
tip has the same `(date, card_slot)`, the tip's `degraded` is `"false"`, and
this run's `degraded` is not `"false"`. Gated behind a non-empty parent, so a
first-of-the-day failure still publishes and *"no commit for today"* still means
*"the run did not finish"*.

It exists because the feed is last-writer-wins under `if: always()`, and in the
EPL lab a late-firing trigger landed past the deadline and, firing last,
replaced a good card with a blocked one. **Comparing `date` alone would make the
evening refresh read as a clobber of the morning card**, so it compares
`(date, card_slot)`.

**Verified against a real git ref across all seven cases**, not by asserting on
strings in a YAML file — `tests/test_card_feed_publish_guard.py` builds a
scratch repository, creates a real `card-feed` ref with a crafted status file,
and runs the actual shell. The brief is explicit that *"string assertions about
shell logic in a workflow file are near-worthless."*

**Never publish the absence of evidence.** The publish runs `if: always()`, but
the first thing it does is read the restore step's outcome: a run whose restore
step did not succeed — the remote could not be asked for `card-feed`, or the run
died before asking — holds no history to publish on top of, so it publishes
nothing, fails the step, and says so in the run summary. *"No commit for today"*
then means exactly what the reader was told it means. The restore step itself
tells an **absent** branch (`git ls-remote --exit-code` exit 2, the legitimate
first run) from a **failed** fetch (any other status); it used to read both as
"no branch yet" and carry on, which would have let a transient fault
fast-forward a one-day tree over the season's. Where the restore succeeded and a
later step lost a local file, the branch copy is carried forward with a warning
rather than dropped. `tests/test_workflows.py` executes the restore block under
stubs with git failing and against a real scratch remote in all three states,
and the publish block with every combination of restore and card outcome.

**A refusal is a verdict, not a fault.** `scripts/run_gameday_card.py` exits `0`
when it ran clean, `1` when it ran and the run is degraded (or it refused for
want of quota), and `2` when it refused deliberately — and every one of those
prints `decision=<word>` before returning. All three are successful runs of the
card step: the card was rendered, the word is published, and the feed carries
it. Only a card that never reached a verdict fails the step — a traceback
(Python's own exit `1`, with no `decision=` line behind it), a killed process,
an exit code the script does not define — because the fault path overwrites the
rendered card with a fault card, and a refusal must not be handed to it. The
status alone cannot tell an exception from a degraded run, since both exit `1`,
so the step reads the pair: a status the script defines AND a decision word it
printed. The word is recorded whenever the card printed one, the fault path
included. `tee` is in that pipeline and its status is never the step's — that
was the original defect in one direction (a card exiting 1 read green because
the pipeline reported tee's 0) and the overcorrection in the other. Because a
degraded card now leaves the step successful, the health step reads the card's
own `degraded=` line rather than inferring health from the step's outcome;
anything but a literal `false` is degraded, and `"unknown"` counts as degraded.
`tests/test_workflows.py` executes the card block against a card of each exit
code, including one killed by a signal.

---

## Link 3 — `CBB CARD RELAY`, a Claude Code cloud routine

> **BLOCKED ON ONE CLICK, AND IT IS THE ONLY THING IN THIS DOCUMENT THAT IS.**
> Creating the routine returns
> `HTTP 403 "You don't have access to a repository this routine uses."`
> The three sibling labs' routines work and they name sibling repositories, so
> the grant is per-repository and this repository is new. No token in this
> environment can change it — listing app installations already returns 403
> here — so it is Cooper's, and it is one click:
>
> `https://github.com/settings/installations` → **Claude** → *Repository
> access* → add **`cbb-betting-lab`** → Save.
>
> The body is built and waiting in `scripts/create_card_relay_routine.py`,
> read off the working `EPL CARD RELAY` rather than guessed — same connector
> uuid, same environment, same transport — so it creates unchanged once the
> grant lands. **Nothing else in the chain waits on this**: the workflow
> publishes to `card-feed` on its own, verified with a real card on
> 2026-09-01, and the feed is readable by anything with repository access.

**It is a relay, not a reader.** It copies the card into Google Drive verbatim
and stops. It summarises nothing, sends nothing, and Cooper never reads its
output.

**One dated file per run.** The Drive connector's `update_file` changes title and
parent only, **not content**, so updating one file in place is not possible —
each run creates `CBB Card <date> <slot>`, and a re-run whose content is
byte-identical changes nothing.

**Cron: `CRON_TZ=America/New_York 52 3,10,17 * 11,12,1,2,3,4 *`** — three runs
a day through the season only, **on the readers' clock**. It comes from
`schedule_contract.relay_cron_expression()`, and
`tests/test_the_card_schedule_survives_cron_lateness.py` checks the whole chain
on real Eastern instants either side of 2027-03-14: both triggers of every
slot, at any lateness the eight-hour wait absorbs, are on `card-feed` at least
30 minutes before the relay run that carries them, and that run has finished
before the slot's read. **The card slots were fitted to this relay schedule on
2026-09-29; the relay did not move.**

| Run (ET) | Catches | Card on `card-feed` by, primary / backup (EST; EDT) |
|:---|:---|:---|
| 03:52 | nothing new — it re-reads the previous evening's card, which changes nothing | — |
| 10:52 | the morning card | 07:20 / 08:20; 08:20 / 09:20 |
| 17:52 | the evening card | 15:20 / 16:20; 16:20 / **17:20** |

"On `card-feed` by" is the slot plus a 20-minute allowance for the run
(`CARD_RUN_BUDGET_MINUTES` — an allowance, because no in-season run exists to
time yet); the tightest cell is the evening backup under EDT, 32 minutes clear
of its relay run. Each relay run is allowed 20 minutes to finish before the
11:15 and 18:15 ET reads, because Cooper's routines have been measured firing
up to fifteen minutes after their cron. The 03:52 run was set for a morning
card GitHub fired on time at 07:00 UTC; no card lands before 07:00 ET now, and
dropping the run is Cooper's to do or not — it costs nothing either way.

**It was `37 9,15,16,22 * 11,12,1,2,3,4 *` until 2026-09-25, and that cron was
wrong twice.** It was sized for 5.3 hours of lateness when the account had
already seen 7.38. And it was fixed in UTC while the readers are not: from
2027-03-14 its late runs are 11:37 and 18:37 EDT, after both reads, for the
whole tournament. A relay pinned to Eastern keeps its gap to the reader
constant; the gap that moves with DST is the one from the UTC card cron to the
relay, and that is the one the test checks in both offsets.

**The live routine is changed by hand, not by this repository.** Its cron is a
top-level field of the routine and can be updated on its own;
`RemoteTrigger get` on `trig_013PaobEWhpXv7vwN3wVxEXS` shows the one it runs.
Anything else in it — the prompt included — lives in `job_config.ccr`, which an
update replaces wholesale.

---

## Link 4 — the chat-side scheduled task, and the one thing Cooper does

**A chat-side task cannot be created from Claude Code and cannot clone a private
repository.** That is why the relay exists at all: the reader can reach Google
Drive and cannot reach the repo. Establishing what the reader can actually access
before designing anything is the whole reason this chain has three links instead
of one.

This is **one paste**, and it is the only setup step Cooper performs. The prompt
is in the final report and in `docs/chat_task_prompt.md`.

---

## Zero email, both halves

1. The card comment **mentions nobody**. `tests/test_gameday_card.py` asserts no
   `@` handle appears.
2. The repository subscription is set to **ignored**.

An `@mention` overrides an ignored subscription, so putting one back into the
comment would resume the emails. Neither half is sufficient alone, and that is
recorded here because the EPL lab learned it by continuing to get email after
doing only one.

---

## Verifying the chain

**A green workflow run is not a delivered card.** The EPL lab spent five days
green and empty. The chain is verified end to end by reading the card that
actually lands in Drive — not by asserting that a step exited zero.

Order of verification, and each step must be observed rather than assumed:

1. The workflow run is green **and** `git show FETCH_HEAD:latest_card_comment.md`
   returns a card.
2. The relay run's final line names a Drive file.
3. That Drive file is opened and read, and its content is the card.
4. The chat task returns the card.

---

## Link 3 is verified, and how

**Status 2026-09-03: the whole chain carries bytes, proven by reading the file
that landed rather than by a green run.**

- `CBB CARD RELAY` — `trig_013PaobEWhpXv7vwN3wVxEXS`, cron (then)
  `37 9,15,16,22 * 11,12,1,2,3,4 *`, next run 2026-11-01 09:37 UTC.
- The Drive file: **`CBB Card CHAIN VERIFICATION 2026-09-03 (safe to delete)`,
  8,013 bytes, `text/markdown`**, read back in full. It carries the status line,
  the whole card verbatim, the accounting identity reconciling at
  `0 priced = 0 no opinion + ... + 0 bets`, every gate with its reason, and the
  real credit count (6 spent, 4,705,916 remaining).

Cooper granted the GitHub App access to this repository on 2026-09-03, which was
the only thing missing. The clone succeeded on the first attempt afterwards.

### The relay refused the first verification, and it was right to

The first attempt reused the production routine with a prompt that said the
offseason guard was *"deliberately lifted for this run only"*. The relay read
`card-feed`, confirmed the data was genuine, and then **declined and sent Cooper
a push notification** rather than writing to Drive.

That was the correct call and the prompt was the defect. It combined the three
features of an exfiltration attempt: override a stated guard, do not notify the
owner, and move private data to an external service. Nothing about the payload
being genuine changes how that reads, and a relay that complied with it would
comply with a real injection wearing the same clothes.

**The rewrite carries none of those.** It is a separate one-off routine, states
plainly what it is and who asked for it, invites the notification instead of
suppressing it, and says "if anything looks wrong to you, say so and stop". It
proceeded without hesitation.

Recorded because it is a live demonstration that the relay's judgment is load
bearing: the routine holds a Google Drive connector and this repository (private when
the chain was designed; public since 2026-09-04),
and the thing standing between those and a bad instruction is that it reads its
own prompt sceptically.

### If it ever breaks again

The routine body is generated by `scripts/create_card_relay_routine.py` and
creates unchanged. `gh api /user/installations` returns 403 from this
environment — modifying a GitHub App installation needs a user-to-server token
issued by that App, which no tool here can mint — so a revoked grant is Cooper's
to restore at `https://github.com/settings/installations`.

