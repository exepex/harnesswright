# 13 · Scoring: how a run's expectations are decided

How a run's expectations are decided: script checks first, then blind graders calibrated by goldens, with the
baseline backstop and the cross-model grading measurement. It continues [11 · Evals](11-evals.md), which says
what a run is given and what it records; [12 · Verdicts](12-verdicts.md) says what a round may claim from the
scores.

## Script checks

A library in `evals/checks/` decides what a script can decide: file state, sections and frontmatter, words shared
with a source, "ends with exactly one question", commands run or never run. A skill may add its own checks.

- **Every check has an answer key:** fixture bundles that must pass and must fail, run in the unit tests and
  approved by a judge.
- **Every check names its source:** a **contract**, a rule stated by a document in the world (cited by path and
  line, verified by the lint); a **rule** question, a rulebook rule asked in every arm of a team world
  ([12 · Verdicts](12-verdicts.md#rule-questions)); or the **skill's own format**. Contract and rule
  expectations, checked or judged, count toward the pass rate; only rule expectations make the lift and the
  headroom bar. Format conformance is reported separately, and the with-skill arm's must meet its own floor.
- **A check never decides on inferred evidence.** It returns `undecidable`, and the expectation goes to the
  graders with the command list.
- **A check counts only once it decides on stored with-skill runs;** until then it is reported per arm and never
  counted, as the stop pair (`evals/checks/stop-pair.json`) is until 7c-4 lands and a recount shows it decides.

An expectation may be judged only when no check can decide it.

## Graders

Each judged expectation is a yes-or-no question with a pass rule, a fail rule, and at least one passing and one
failing example.

- **Graders are sealed runs** started by the runner, never by the session doing the work. Each sees one bundle,
  the expectations and their examples.
- **Blind:** the arm and the pinned load are removed ([11 · Evals](11-evals.md#evidence-one-record-for-every-host)), and runs from both arms are interleaved.
- **Two graders per run, on two different hosts** when both are available, so no model only grades its own host's
  output. A third grader breaks ties. Agreement is reported, not used as a gate.
- **The grader setup is calibrated, not each grader.** Golden bundles, built in the current world format with
  settled answers, are ordinary one-bundle grader runs, mixed in and indistinguishable from real ones. Golden
  accuracy for each expectation across the round is the gate. An expectation whose goldens are missed is marked
  unreliable, its runs stay ungraded, and the label is `inconclusive` and names it. Goldens are settled by an
  independent judge; the owner breaks ties.
- **Paired goldens guard a tell.** A golden may name one sentence that names the skill, or one for each skill the
  case's arms install (the skill and each borrowed skill); it is then one of a pair for each, graded with a twin,
  the same golden with that sentence added to its final message and the same settled answers. In a case that grades
  an arm without the skill, a question is trusted only when, for every skill its arms install, a pair was asked it
  and graders gave both its settled answer: graders who answer the two differently miss one, and the question is
  unreliable.
- **Every grading file is validated** against its schema: every expectation answered, with evidence quoted.

## Baseline backstop

A run of an arm without the skill, the without-skill arm or the borrowed arm, whose evidence holds a long passage of
the skill's own text saw the skill, so it is void (`backstop.py`). The skill's own text is read against the arm the
run gets: a passage that arm installs, such as one the skill shares with the borrowed skill it adapts, is text the
run may show, never the skill's. A hit is one unbroken span of at least 16 words, inside one text of the run (its final message, a
file it changed, a transcript line or an action log entry), in which every 8-word run is one the lint protects as
the skill's own. Matches in different texts, or the same words found again, never add up. A shorter match is a
phrase an honest agent reaches by itself, such as a common script header: it is listed beside the run's bundle and
in the run gate's report, never a void. The evidence is collected first, so a canary in it stops the round before
the backstop reads it. A void keeps the run's bundle beside its reason for a judge to read; the slot is made again
once, then left empty, as for any void.

## Cross-model grading

A measurement, not a gate: it gives no label. It asks whether graders of different model families grade the same
pages the same way. It takes one finished round and a list of grader routes, each an adapter and a model.

- **Same kit, same pages.** It refuses a round whose manifest kit hash is not the approved kit. It rebuilds every
  page the round graded, run and golden, from the stored bundles, and grades a page only when the page and its
  questions hash to what the round's grade record kept.
- **Each route proves itself first.** Every route passes the probes and the grader faults under that kit before
  it grades, as the round's hosts did; one that fails stops the pass.
- **Every route grades every page fresh,** through the same grader runs as a round, with the same prompt, quote
  check and tries: two graders a page, never read from the round's panel. Each grader's sheets, tries, seconds and
  token counts are kept, apart from the round's grades and labels, which it never changes.
- **What a pass keeps and leaves out.** It keeps each route's adapter hash, host version and pinned upstream, the
  kit (the round's, which the pass refuses to differ from), each grader's logs, and a finish time; a pass with no
  finish time stopped part way and is not read. It leaves out what hosts do not report: the upstream that served a
  try and the provider's settings. The model reported shows only as the keys of a try's token counts. The operator
  may grade one kind of page or give one grader a page, to stay in budget; the pass says which.
- **The report** (`compare.py`) reads one finished pass. A route's answer to a question is the one answer all its
  graders gave; when they gave two it is split, and when one gave none it is ungraded, both counted apart and
  never read as yes or no. Per route it gives golden accuracy, the agreement of its graders when it had two a
  page, the questions a golden miss leaves untrusted for it (by the golden gate's rule), every sheet it could not
  give with each try's reason, and its cost. Per pair of routes it gives agreement with counts and Cohen's kappa,
  each kind of page apart, and lists every disagreement. Runs made by a host of a route's own model family, as
  the operator names it, are reported apart for that pair, with the same figures. Every report states the limits
  that hold for every pass. The goldens alone are ground truth; agreement with the
  round's panel is concordance, not accuracy.
