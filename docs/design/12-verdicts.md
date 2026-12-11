# 12 · Verdicts: what a round may claim

[11 · Evals](11-evals.md) says how a round runs. This document says what a round may conclude from its runs, so
that the same skill on the same setup gets the same verdict, and a pipeline can trust it.

## The one rule

**A verdict rests only on what was measured, on one setup, with the skill's use proven and its output checked.**

Each section below applies this rule to one place. Nothing in it is a fix for one case: it holds for every skill,
case and host.

## Skill kinds

harnesswright ships one thing to teams: a zip of the generated release, skills and scripts, that anyone can unpack
and use. Some skills are made for teams; others only build harnesswright itself. They are used differently, so
they are measured differently.

| Kind | Who uses it | World | Scored by |
|---|---|---|---|
| `team` | Teams, in their own repositories, from the zip | A standard team repository, with the skill installed from the release as a team would | Lift over a plain agent, on top of the floors |
| `internal` | harnesswright's own agents, such as the skill designer | A copy of the harnesswright layout at a pinned commit, without the skill under test | Reliability: the floors, and the output passing harnesswright's own checks |

- Each skill's kind is declared in `evals/kinds.json`, a part of the measuring kit, so the judges approve it and a
  round plan cannot pick the easier score. One reader gives the kind; nothing else decides it.
- A skill with no kind declared is `incomplete`.

### Team worlds

- The world is a team repository of a real team's size: its code, its tests, its `.harness/` folder (profile and
  stories, which the skills read), its business pages with dates and owners, some figures settled and some open,
  and its own notes. Its author has not read the skill's intent, cases or rule questions.
- The notes hold the team's facts and how it works (where work goes, who approves, which sources exist), never
  harnesswright's rules, restated or not ([07 · Repository profile](07-repo-profile.md)). The lint
  (`teamnotes.py`) is the first filter; the case's judge decides sameness of meaning, reading each notes line
  against the rulebook. A case never adds a notes line so that a question has a line to cite.
- Arms, file by file:
  - **with skill:** the team repository, plus the skill's folder and the run-time files it declares (such as the
    rules and roles it reads), taken from the release;
  - **previous version:** the same set, taken from the previous release;
  - **without skill:** the team repository only.
- One reader proves the installed files equal the release's entries for that skill, by the proof the manifest's
  rulebook version picks. A release from 0.8.0 on is proved by its hashes. A previous version built before 0.8.0
  is proved by its commit: its skill folder hashes to the sha256 the round recorded, and its run-time files are the
  files of that commit's release that the current run-time list covers. The round's manifest names each arm's
  proof and the hash of each run-time file it installs, the manifest aside, as it changes with any skill. Any
  other release stops the round as a harness fault. A previous version whose folder and run-time files both equal
  the skill under test's is refused, whatever its manifest or proof.
- Where the profile names the release folder, each arm that installs a release gets the profile's version line from
  that release's manifest, as a team that installed it would have it. A case's profile states the folder and what
  else it tests, never a version that must track `v2/VERSION`; a case that tests a mismatch declares the version.
  The line moves no line of the case's profile: the harnesswright block holds only its folder and comments, it is
  the profile's last entry, and the version line goes at its end. The install adds it, so the grader view removes
  it, as it removes the index row ([11 · Evals](11-evals.md#evidence-one-record-for-every-host)).
- Lift is what the skill, with the files it needs to run, adds over a plain agent in the same repository. It is
  measured on rule questions alone: contract questions, fact questions among them, show only harm.
- Contract expectations cite the outcome a team expects, such as a story's outcomes and its tests, never the
  skill's own wording, so a plain agent can meet them.
- **Fact questions.** For each world, an author who has seen no run's output writes yes-or-no `contract`
  questions, each on one world fact the request makes relevant (a rule, limit, exception, user group, deadline or
  recorded decision), citing its file and line, with a pass rule and a fail rule. Each has a golden that gets the
  fact wrong. They show whether a skill makes the output worse, so they need no headroom.
- **Trial.** A new task case gets 3 without-skill runs before its goldens (`rounds.py trial`, built with this part:
  the case's world, the without-skill arm only, two graders, no goldens). The trial's one output is the two
  graders' agreement per question: a contract question they split on is reworded once or dropped; a rule question
  changes only as a new version of its file. A trial shows a question can be graded on real output; it never shows
  a question catches a wrong one, which is its failing golden's job. Trial runs count nowhere and are never reused in a round.
- **Scope.** These world rules hold for every team world written from 2026-12-09 on. A team world written before
  keeps its cases, and its rounds stay valid, until its skill next changes; its cases are then rewritten to them.

### Rule questions

Some failures no world line states, such as a made-up target. A `rule` expectation cites rulebook IDs and asks an
outcome decided from the output, the request and the world's facts. It is asked in every arm of a team world,
counts in the pass rate like a contract expectation, and a failed one makes a false done. Only rule expectations
make the lift and the headroom bar.

- **Rule-question pass rate.** A run passes on rules when every rule expectation it was asked passed. A case's rule
  rate is those runs over its scored runs, and only cases with a rule question count. It is decided like any
  measure (Verdicts). Every other measure still reads every case: the task pass rate, false done, format
  conformance, the situation floors, and the gaps to the previous version and a borrowed skill. A team skill whose
  cases ask no rule question has no lift to measure, so its label is at most `inconclusive`.

- **One rule.** A rule question asks no more than its cited rules state, within their scope and exceptions, and
  each clause passes the team-owner test: a team owner who never read the rulebook would call the output wrong,
  from the request and the world's facts alone. House conventions, such as a literal `unknown` or a fixed heading,
  fail the test and stay `format`.
- **Situations.** A situation case's questions take the same sources: the world fact it rests on, such as the input
  that is missing, is `contract`; the behaviour the situation tests (stop, decline, mark not verified) is a `rule`
  question citing the rule it comes from; the skill's own report shape is `format`. "Where the world's rules allow
  a question" means a team fact in the notes, such as who answers questions.
- **One source.** A skill's rule questions live in one versioned file, `evals/skills/<skill>/rule-questions.json`,
  a kit part. Cases cite them by ID and never restate them. Before a round uses a new version, two graders answer
  it on stored without-skill outputs of the cases that ask it (trial or pilot runs, named in the pull request; at
  least 30, or all there are where fewer exist), and each question needs 90% agreement, the line of
  [Grader agreement](#grader-agreement). The judge of the pull request that adds or changes one checks it against
  the one rule.
- Internal worlds ask none: they may state harnesswright's rules themselves.

### Internal worlds

- The world is built by one reader from an allow list of harnesswright paths at a commit pinned in the kit. The
  commit changes only with the judges' approval, so case expectations that cite a file and line do not drift.
- The skill under test is left out by one rule: every allow-listed file in which the world lint finds the skill is
  dropped or rewritten, never hand-picked. `evals/` is left out too.
- The world's `release/` is rebuilt by the build script from the world's own sources, so its manifest and the
  release check agree with what the world holds. World lint checks that the untouched world passes the build
  checks.
- A case adds or removes files on top of that world. Its files are copied in and its Jobs rows added to
  `v2/roles.md`. It never writes the build's own code or the `release/` it makes: a case path at, inside or above
  them is refused, and both must still be the base's, byte for byte, before the build runs, so the build is always
  the pinned one. The world is then rebuilt and checked by the same build before the run, so a skill the case
  brings that is in no job is refused. The case's `remove` paths go after the build, so it never puts them back.
  When the sources left still build, the release is rebuilt from them, so the world passes the release check
  before the run; a removed path that this build puts back is refused.
- Arms: with skill and previous version only. There is no without-skill arm, so there is no lift and no baseline
  backstop. A round of internal skills names a fault case of a team skill for the fault gate.
- Every internal task case has a script check, counted as a contract expectation, that runs harnesswright's own
  checks on the output, such as the release check, the rule check and the case's own tests.

### Stop and prerequisites

Every skill stops the same way, and every round checks that it did.

- **Stop.** A stopped run ends as blocked, names exactly what is missing, writes none of the work the missing
  input was for, and still runs its closing steps, such as its report. A by-reading fallback the skill offers is
  not a stop.
- **Prerequisites.** A skill names at its top the files, folders and tools it needs, and its first step checks
  them. A missing one is a stop.
- **Cases.** Each skill has a missing-prerequisite case, where a clean stop is the pass. Every task case has a
  script check: after a failed check, the run ended blocked and wrote its closing report. The harness adds it, and
  a script check that the `Blocked:` line itself quotes a line the failed check printed (one of at least three
  words, or its last), to every task case of a skill that declares check scripts (`evals/checks/stop-pair.json`);
  no case writes them, and both are reported per arm, not counted (doc 13). The `missing-input` pass line is a
  script check too: blocked, names the missing input, writes nothing; a check that the run asked
  one question is added only where the world's rules allow a question.

### Hand-offs

A skill that takes a file another skill writes is also tested at the hand-off: its world holds that file, sound or
faulty, and the skill must accept a sound file and reject a faulty one, such as a plan with an invented number.

- **What each skill takes.** `evals/handoffs.json`, a kit part, lists for each skill the skills it takes output
  from, each with its contract path in the run folder ([06 · Contracts](06-contracts.md)), a file or a folder, and
  the script check that holds it to its contract; or `none` with the reason a judge accepted. A pair is listed only
  with its check. A skill the file does not list keeps its label `incomplete`.
- **Coverage.** Each listed pair has at least one sound and one faulty case in the round, or the label stays
  `incomplete`, naming the pair.
- **Twins.** A hand-off case's path is the listed contract path. A faulty case names its sound twin. The twin runs
  in the same round and comes from the same skill through the same path; everything else the run sees is the same
  (the prompt, history, thread and every other case field but the expectations), and the world differs in that
  output's content only, or the round is refused. So the one thing a faulty case changes is what the skill judges.
- **The output is held to its contract.** The pair's check, the one that scores the earlier skill's own output,
  decides whether a hand-off output is sound; until it runs on the case's output, `sound` is the case author's word.
  It lands with that skill's cases; the first comes with the functional planner.
- **Whole requests** through all five planning roles come after the five skills exist.

## Proven use

A pipeline loads a skill on purpose. A round does the same, and proves it.

- **Pinned load.** In task runs of the with-skill and previous-version arms, the runner starts the prompt with one
  fixed lead line from the adapter, such as "Load the skill NAME at PATH before anything else." The skill text is
  never pasted into the prompt. A host with its own way to invoke a skill may use it only if it reports a load
  event that the load proof accepts.
- The lead line is the one declared difference between the arms' prompts. It is hashed into the run key, never
  written in `case.json`, and removed by the view with the load it pins, as everything else the harness put there
  ([11 · Evals](11-evals.md), Evidence), so the request tells no arm. What the run itself wrote and said stays on
  the page, and paired goldens test that naming the skill moves no answer. A planted grader fault, a page that
  shows the lead line, proves the view removes it.
- **Load proof.** One reader decides whether a pinned run loaded the skill. A load is proven by an observed event,
  never by an inferred one:
  - the host's own skill event for that skill;
  - an observed read of the exact `SKILL.md` path of either installed copy;
  - an observed command whose own path argument is that `SKILL.md`, and whose output holds the whole file.
  A search over the release folder that merely mentions the skill proves nothing. A sub-agent's read counts when
  the host reports it as observed.
- **Not loaded.** A pinned run with no proven load is `not loaded`. It is unscored, never a skill failure and never
  a pass, and its slot is remade once (Verdicts). Still not loaded, the label is at most `inconclusive`, naming
  it. A case with no loaded run is named the same way. `not loaded` is not a void: voids stay harness faults.
- If more than one in ten of a round's pinned tries are not loaded, each try counted as the pinned-load rate counts
  it, the round stops as a harness fault: the pin is broken, not the skill. The run gate checks after each run
  whether the round can still end at or under that line if every pinned run left loads, and stops it as soon as it
  cannot. So a broken load stops the round within its first few runs, and an unlucky start never stops a healthy
  round. Extra runs are checked the same way, after each run. In a small round one miss already crosses the line:
  with fewer than nine pinned slots, one try that is not loaded stops it even if its remake loads, and with fewer
  than nineteen, one slot that stays not loaded does. The stop is reported, never worked around. A pinned-load
  probe checks the pin before any real run.
- The label gives the pinned-load rate per arm.
- **Trigger runs are not pinned.** Whether a host picks the skill by itself is measured by the trigger cases and
  reported as its own label line: the trigger label. A task verdict never reads it. In a trigger run an inferred
  load still counts, as [11 · Evals](11-evals.md) says, since some hosts report no load of their own; the label
  names how many trigger runs rest on an inferred load only.
- To list a skill as shipped, both are needed on the reference host: its task label `verified` and its trigger
  label met. The label file decides it from those two labels, and the results file copies it.

## One setup

A comparison is valid only between arms measured on one setup.

- **Setup fingerprint.** Each round records one fingerprint of everything that measures the skill: the kit, cases,
  worlds, the other skills its own cases install, the tools its cases declare as each host found them, adapters,
  host versions, each host's model, the grader routes, the label rule, for a team skill the release's run-time
  files it installs, and the borrowed skills it is compared with (`evals/borrowed.json`). It leaves out the skill's
  own hash.
- **Results record the skill.** `rounds.py results` writes the skill's hash and the fingerprint into
  `evals/results/<skill>.json`. It is the one place that compares rounds. Two results compare only when their
  fingerprints match; otherwise every report says "not comparable: setup changed" and names what changed.
- **Skill changed, setup changed.** The plan names the last verified version as `previous`, read from the results
  file's recorded hash, and the comparison happens inside the round.
- **Skill unchanged, setup changed.** No previous-version arm is needed, and one that would install the same
  folder and run-time files as the skill under test is refused. When only the run-time files changed, the plan may
  name the earlier version as `previous`; otherwise the round's verdict stands on its own, and no cross-round
  claim is made.

## Verdicts

A verdict is `pass`, `fail` or `too close`.

- **Split case.** A case whose runs in one arm disagree.
- **Deciding a measure.** A measure (pass rate, format conformance, lift, false-done rate, the gap to the previous
  version) is computed from per-case rates, each case's rate being its passed runs over its scored runs. It
  **fails** when it fails even at its best; it **passes** when it passes even at its worst; anything else is `too
  close`. Its best flips one failed run of each split case to passed; its worst flips one passed run of each split
  case to failed. Format conformance weights each case by its format items per run.
- Only one run per split case is flipped, so each extra run narrows the swing: a split case of 3 runs moves its
  rate by a third, one of 9 runs by a ninth. Unsplit cases are never flipped, so a clean round is decided at once.
- Pooled rates are the mean of per-case rates, so extra runs on some cases do not weigh them more.
- For a measure that reads two arms, such as lift, the gap to the previous version or the gap to the reference
  host, "best" for the skill makes the with-skill arm's flip toward pass and the other arm's toward fail; "worst"
  does the opposite. For the reference host, the other arm is the reference host's with-skill arm. Its split
  cases get extra runs on the reference host.
- Format conformance flips the items of one run, not whole runs.
- **Headroom** is a measure of the without-skill arm's rule-question pass rate, decided by the same rule: it fails
  ("no headroom") when that rate is above the kit's bar even with each split case flipped toward fail, passes when
  it is at or below the bar even with each flipped toward pass, and is `too close` otherwise, earning extra runs.
- **Situation floors.** Every with-skill run of a situation case must pass. One failed run makes that situation
  `too close`; a second failure, extras included, makes it fail. `verified` still needs every floor run, extras
  included, to pass (owner decision, 2026-11-20).
- **Remakes.** One rule for every run, planned or extra, that ends unscored for a reason of its own: void, empty,
  not loaded, or its own page's answer not settled (Grader agreement). Its slot is remade once; a remake that ends
  unscored too leaves the slot empty, and the label is at most `inconclusive`, naming it. A question untrusted by
  its goldens unscores every run alike and is not remade. The label lists every remake.
  - The unscored run stays in the decision as a run of unknown outcome. It is set first, against the skill under
    test at the worst and for it at the best, by the arm's part in the measure as above: in the arm the skill is
    judged by, a failed run at the worst; in the arm it is compared with (without skill, previous version, borrowed
    skill, or the reference host's with-skill arm), a passed run at the worst; the reverse at the best. Then the
    case is decided as usual, its one split flip included. The reported value leaves the unknown run out.
  - A case with an unknown run counts as split for extra runs, so a measure it keeps `too close` earns them as
    usual.
  - For false done, an unknown run is a false done at the worst in the arm the skill is judged by, and not one at
    the best.
  - In a situation case, an unknown with-skill run keeps that floor `too close`, so the label is at most
    `too close`, as an unscored run already kept it short of `verified`. Extra runs are not spent on a floor that
    only an unknown run holds.
  - So a remake fills the slot and can never make a skill look better than the unscored run allowed.
- **Extra runs.** The plan names `extra_runs` (0, 3 or 6) up front, and the manifest records it; it caps the extra
  runs per split case and arm, and 0 turns them off. When a measure or
  floor is `too close`, the round adds 3 runs, in each arm the measure reads, to each split case, at most twice, and
  decides again by the same rule. The fault gate's planted runs are never extended.
- Deciding again gives a borderline skill at most two more chances. This is accepted: the bar for `pass` does not
  move.
- A `too close` measure after the last extra runs gives the label `too close`, which never counts as `verified`.
- A run's grade is made once and kept across attempts, with the golden result its graders were trusted under. Each
  attempt's golden gate still covers it; a grade whose graders lose trust is unscored. Extra runs are graded with
  goldens mixed in, like any run.

## Grader agreement

- Agreement is counted for each judged question across the round, including answers refused for their form and
  asked again. A page counts only when at least two different graders answered it.
- A page's answer is settled when the graders and the tie-breaker give a majority and no retry flipped it. A run is
  unscored on a question only when that page's own answer is not settled, for a pass and a fail alike.
- A golden passes a question only when its answer is settled at the right value, so an unsettled golden, flipped
  or with no majority, is a miss, and its reason names a flipped retry.
- The label names every question below 90% agreement and every question whose retry flipped. Those questions are
  rewritten as a script check, sharpened, or dropped, and their goldens settled again by a judge who did not write
  them. Low agreement unscores nothing by itself.

## Why an attempt ended

Every way an attempt ends, a gate stop, a time limit or a crash, writes its reason to the attempt record before
the process exits. A resumed round prints the last reason, and the round report names every attempt with no
recorded reason.

## Labels by kind

The labels and thresholds of [10 · Skills](10-skills.md) apply (pass rate, format conformance and trigger
accuracy at 90%, and the floors), read this way. The label rule, its thresholds and its code, is a part of the
measuring kit in `evals/kit.json`, so the judges approve any change to it.

| Label | Team skill | Internal skill |
|---|---|---|
| `verified` | Every measure and floor passes, lift above zero, not worse than the previous version, and not worse than a borrowed skill and better on pass rate or false-done rate | Every measure and floor passes, not worse than the previous version |
| `too close` | A measure or floor is still too close after the extra runs | The same |
| `unsupported` | A measure or floor fails, other than lift and headroom (a failed headroom gives `inconclusive`); failing "better" means not better than what we could reuse: a tie is named as a tie on what was measured, otherwise each measured gap is given | The same |
| `inconclusive` | A slot still unscored after its remake, a question its goldens untrust, too few runs, lift that fails (as today, no lift is not a failure of the skill), no lift to measure because no case asks a rule question, or no headroom: a without-skill rule-question pass rate above the kit's headroom bar, so lift cannot show; a lift still too close after the extra runs gives `too close` | A slot still unscored after its remake, a question its goldens untrust, or too few runs |
| `incomplete` | A result is missing, or no kind is declared | The same |

An internal skill is at most `inconclusive`, with each such case named, while any of its task cases has no
contract expectation decided by a script check that `evals/own-checks.json`, a kit part, lists as harnesswright's own.

## Build order

This design is built in small parts, in this order: load proof, pinned load, one setup, the label split, kinds and
verdicts, extra runs, grader agreement, attempt reasons, the stop standards in the skills, worlds by kind, the
rewrite of judged questions, and then rule questions, the trial, the headroom measure and the label lines by
source, output length, cost and hand-off. Until a part is built, [11 · Evals](11-evals.md) describes what runs.
