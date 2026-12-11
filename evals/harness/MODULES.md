# Eval harness: parts

Each file of the harness and what it does. How they fit together is in [README.md](README.md).

| File | Does |
|---|---|
| `manifest.py` | The one description of a folder: every path with its kind (folder, file, link), mode and hash |
| `cases.py` | Reads `evals/skills/NAME/cases/<case>/case.json` and checks it against one schema |
| `registry.py` | The kit parts that list what each skill is held to: its kind, its pressure situations, the skills it takes files from, and harnesswright's own checks |
| `handoffs.py` | Hand-off cases: the twin rule a round's plan is held to, and each listed pair with no sound or no faulty case |
| `codehost.py` | Reads and checks a thread case's recorded pull request, `thread.json`, the one thread the stand-in code host answers from, and lays the stand-in out for the run's `/opt/gh` mount |
| `ghanswers.py` | The stand-in code host's one decider: what `gh` prints for a call, from the thread, or a limit for a call it does not list; answers `gh api` by one route table; runs in the jail, standard library only |
| `ghcalls.py` | The limit void from the stand-in's reports through the gate, and the per-arm code host count |
| `ghcli.py` | The decider's other commands: `gh pr view` (text, comments, `--json`), `gh repo view`, `gh auth status`, as the CLI prints them off a terminal |
| `ghstand.py` | The stand-in `gh` the jail mounts: prints the decider's answer, hands `--jq` to `jq`, says "not supported" on a limit and reports the call through the gate |
| `skills.py` | Reads a skill folder and its frontmatter, and checks that a folder holds only allowed entries |
| `world.py` | Plans and builds both arms of a case, and proves each is exactly what the case says |
| `internal.py` | Builds an internal skill's world: the kit's allow list at its pinned commit, without the skill under test by one rule whose dropped and rewritten lines must equal the kit's approved list, its release rebuilt and checked, every Markdown link inside the world, with the case's own files on top |
| `stated.py` | Holds a case's texts to its built world: a version is the world's v2/VERSION or one raise of it, a commit is of its history or spelled by a world file, and no world line is named by its number |
| `teamnotes.py` | Holds a team world's notes to the team's own rules: no harnesswright rule ID or rule text outside `.harness/` |
| `teamrelease.py` | Proves a team skill's folder, and the run-time files its world's profile asks for, against the release manifest's hashes |
| `loadstop.py` | The load stop: the one rule for when a round stops because its pinned runs do not load the skill |
| `lint.py` | Rejects a case whose world or prompt is unsound, from one list of what the run can see |
| `cited.py` | What a case's expectations cite, held where it is cited; a task case has a contract or rule expectation |
| `rulequestions.py` | A team skill's rule questions: its one versioned file, each question citing active rulebook rules, read into the task cases that cite it by ID |
| `textruns.py` | Text as the lint reads it: folded words and runs of consecutive words |
| `contain.py` | Builds one run's environment, home and jail from one list of mounts |
| `audit.py` | Runs inside the jail before the host starts and checks it against the same list |
| `gate.py` | The jail's one way out: a proxy that passes on only the host's model hosts |
| `powers.py` | The power table of each mode, and the probe that proves the jail gives exactly that |
| `host.py` | The one contract between the harness and a host's adapter, and the one place a host runs |
| `probes.py` | The probes each host passes before real runs, and the tools and drift record |
| `ghprobe.py` | The code host probe: in task mode, the host reads a probe thread through the stand-in `gh`, so a run that loses it from PATH fails before any thread case |
| `scrub.py` | The one way out of a run: a canary stops a value, then every credential is redacted |
| `evidence.py` | Turns one run into a bundle: a scrubbed record and blobs named by their hash |
| `view.py` | The grader view of a bundle: everything the run wrote and said, without what the harness added (`view.ADDED`) |
| `faults.py` | Plants each fault of the catalogue, `evals/faults/harness.json`, and runs the gate that must catch it |
| `look.py` | Runs a harness program inside a run's jail, to see what the run can see, whatever its host did |
| `host_faults.py` | The faults of a host, its memory and its log, planted and run by the rule of `faults.py` |
| `grading_faults.py` | The faults of grading: a sheet, the goldens and the view, planted on the repository's goldens by the rule of `faults.py` |
| `panel_faults.py` | The fault of a split panel of graders and its tie-breaker, planted on the repository's goldens as `grading_faults.py` plants |
| `tells.py` | What a grader view shows of what the harness added: a lead line, a real folder, an overlay file, an arm word outside a world file both arms are built holding byte for byte |
| `grader_faults.py` | The faults of a grader's own run: a grader that writes to its folder or reads outside it, run through `grader.grade` in the jail |
| `checks.py` | The one way a script check decides an expectation from a bundle, and its answer keys (`evals/checks/`) |
| `kit.py` | The measuring kit's files and hash, the judges' approval record, and the kit check |
| `grading.py` | What goes to graders, the one page a grader reads, and the check of an answer sheet |
| `grader.py` | One sealed grader run, the panel of graders of a page, and the blind order of a round's pages |
| `goldens.py` | Hand-made runs of a case with settled answers, built as runs, and the golden gate |
| `rounds.py` | A round's plan file and its manifest: the hash of every input and each host's version, written once to the store |
| `sources.py` | What a round reads from the repository: its commit, the hash of a folder's tracked files, a skill's hash and upstream, and a previous version of a skill |
| `gates.py` | `round run`: a planned round through its gates in order, the first that fails stopping it, each outcome in the attempt record |
| `pregates.py` | The gates of a round before any run: the kit check, the lint, the probes and the faults, which `gates.py` runs first |
| `trial.py` | The trial of new task cases: 3 runs without the skill, graded with no goldens, for the graders' agreement per question |
| `extras.py` | The extra runs gate: 3 more runs of each split case a too-close measure or floor reads, capped by the plan's `extra_runs` |
| `agreement.py` | Grader agreement per judged question over every page and answer, and the questions to rewrite |
| `grades.py` | The grade gate: what no check decided, answered by blind panels with the goldens mixed in, trusted only where the goldens were |
| `borrowed.py` | The borrowed skills a skill is compared with: the one reader of `evals/borrowed.json`, each folder pinned by hash and held to its `borrowed/README.md` row |
| `arms.py` | The arm table: what each arm of a round installs, whether its task runs pin a load, whether the backstop reads it, and how a label compares it; every reader takes arms from it |
| `runs.py` | One run of a round, named by the hash of its inputs, stored once, kept on resume, and void only for a harness fault |
| `backstop.py` | The baseline backstop: a without-skill run holding a long passage of the skill's own text is void |
| `remakes.py` | The remakes gate: the slots an attempt owes a remake (a first void, a run whose own page is not settled), the marker it writes, which attempt is the round's result, and which slots were remade (`remade`, the label's list) |
| `labels.py` | The label gate: each skill's label on each host, by the thresholds of 10 · Skills, from what the round stored |
| `rates.py` | Rates as the mean of per-case rates, split cases, and the one rule that decides every measure `pass`, `fail` or `too close` |
| `decision.py` | The task label of a skill on one host by its kind (`evals/kinds.json`), from its measures, with each gap and doubt named |
| `verdicts.py` | The task verdict: a task run's outcome and a skill's measures on one host, which `decision.py` labels |
| `triggers.py` | The trigger label, a line apart from the task label: whether a trigger run loaded the skill exactly when it should, and the test split's accuracy against its threshold |
| `measures.py` | The label file's other measures: void rate, pinned-load rate, golden accuracy, faults, inferred evidence, format conformance, and cost per arm |
| `versions.py` | The verified version a plan is held to: a skill changed since it, with a task case, runs it as `previous`, and a round name sorts after every round its skills recorded |
| `results.py` | `round results`: a finished round's labels copied whole into `evals/results/<skill>.json`, named by its manifest, kit and archive |
| `setups.py` | One setup: the fingerprint of everything that measured a skill in a round, except the skill, and the parts in which two setups differ |
| `regrade.py` | Cross-model grading: every page of a finished round graded again by each grader route, after it passed its probes and grader faults, apart from the round's grades |
| `relabel.py` | A relabel: a labelled round's stored runs graded again under the kit as it is now, in a copy of the round in a new store, through its gates with a run gate that makes no run |
| `compare.py` | The cross-model comparison report of one finished regrade pass: per route golden accuracy, grader agreement, untrusted questions, refused sheets and cost; per pair agreement, Cohen's kappa and every disagreement |
| `prices.py` | What a run cost: its token counts by model, priced by the one dated price file |
