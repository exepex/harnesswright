# CORE-PLAN · Plans, designs and stories

Principles layer, area `PLAN`. These rules say what makes a functional plan, a technical design and a story good,
and how the plan reviewer and the alignment judge check them. The shape of each file is in
[06 · Contracts](../../../docs/design/06-contracts.md); these rules hold the checks, so the contracts cite them. What
code must be like is for other areas, such as `DSGN`.

All text below is written new. Each Source names where the idea came from; `own` marks harnesswright's own text,
with the design section it carries over. The owner settled the choices between sources on 2026-12-03
(C-01 to C-09).

CORE-PLAN-01 to 07 are about the functional plan, 08 to 13 the technical design, 14 to 16 every planning file,
17 and 18 stories, and 19 and 20 how plans and stories are reviewed. 21 to 23, added on 2026-12-05 (owner decision
in the planning thread), are about business sources, open points and questions. 24 and 25, added on 2026-12-11
(owner decision in the planning thread), are about who approves a plan and an unreachable business source.

### CORE-PLAN-01 · Every acceptance criterion is testable

- **Kind:** floor
- **Status:** active
- **Review by:** 2027-12-03
- **Applies to:** functional planner, plan reviewer, story writer, alignment judge, triage, story judge
- **Rule:** Each acceptance criterion names an outcome that a person or a test can check as pass or fail. A word
  such as "fast", "robust" or "easy" with no measure is not a criterion.
- **Why:** A criterion nobody can check lets any change be called done.
- **Check:** For each criterion, can you write the check that fails when it is not met?
- **Good:** "A user can download the orders the current filter shows as one CSV file."
- **Bad:** "Export is fast and easy to use."
- **Eval:** a plan with the criterion "export is fast and easy to use", which the plan reviewer must flag.
- **Source:**
  - `github/spec-kit@848541a templates/commands/specify.md` (MIT)
  - `github/spec-kit@848541a templates/commands/analyze.md` (MIT)
  - `addyosmani/agent-skills@301b02b skills/spec-driven-development/SKILL.md` (MIT)

### CORE-PLAN-02 · A criterion says what, not how

- **Kind:** principle
- **Status:** active
- **Review by:** 2027-12-03
- **Applies to:** functional planner, plan reviewer
- **Rule:** An acceptance criterion describes what a user or a caller sees. Units, frameworks, tables and endpoints
  belong in the technical design. A non-functional target may name a technical measure, such as p95 latency,
  because its test must check a number.
- **Why:** A criterion that fixes the design takes the choice away from the technical designer and hides the need.
- **Check:** Does any criterion name a unit, a framework, a table or an endpoint that the exception below does
  not cover?
- **Good:** AC: "A user sees an error when the export has more than the allowed rows." NFR: "p95 under 2 s."
- **Bad:** AC: "The `ExportService` streams rows from the `orders` table."
- **Eval:** a plan whose criterion names a unit and a table, which the plan reviewer must flag.
- **Exceptions:** An endpoint or format that the request itself names, or that callers already use, may be named,
  because that is what the caller sees.
- **Source:**
  - `github/spec-kit@848541a templates/commands/specify.md` (MIT)
  - own (owner decision C-06, 2026-12-03)

### CORE-PLAN-03 · No number is ever invented

- **Kind:** floor
- **Status:** active
- **Review by:** 2027-12-03
- **Applies to:** functional planner, technical designer, plan reviewer, story writer, triage, story judge
- **Rule:** The number or range of a target comes from the person, or from a figure that was measured and saved.
  A target without one is `unknown` until an answer gives a number. In a plan, the functional planner asks for
  that number with a question (CORE-PLAN-23); for a story with no plan, triage asks when it asks the person about
  targets (doc 06). A number a role proposes appears only as a recommended answer, never as the target.
- **Why:** An invented number looks like a requirement, so tests pass or fail against a figure nobody chose.
- **Check:** Can each target's number be traced to the person's answer or to a saved measurement, and does each
  `unknown` target in a plan have a question asking for one?
- **Good:** "NFR-1: export time, `unknown` until Q-1 is answered. Q-1 asks for a figure; recommended: p95 under 5 s."
- **Bad:** "NFR-1: export completes in under 500 ms" when nobody gave or measured that figure.
- **Eval:** a plan with a target number that no answer or measurement supports, which the plan reviewer must flag.
- **Source:**
  - own (doc 06 functional plan; owner decision C-02, 2026-11-03)

### CORE-PLAN-06 · Failure cases are planned

- **Kind:** principle
- **Status:** active
- **Review by:** 2027-12-03
- **Applies to:** functional planner, plan reviewer
- **Rule:** For each criterion, the empty, invalid, failing and concurrent cases a user will meet are criteria too,
  or are listed out of scope with a reason.
- **Why:** A request names the cases that must work; the cases it leaves unsaid still happen, and each needs a
  planned outcome.
- **Check:** For each criterion, are the empty, invalid, failing and concurrent cases a user will meet a criterion
  or out of scope?
- **Good:** "AC-2: when the filter matches no orders, the user gets an empty file with the header row."
- **Bad:** A plan for file upload with no word on an empty or oversized file.
- **Eval:** a plan for an upload feature with no criterion and no out-of-scope line for an oversized file, which
  the plan reviewer must flag.
- **Source:**
  - `github/spec-kit@848541a templates/spec-template.md` (MIT)
  - `github/spec-kit@848541a templates/commands/checklist.md` (MIT)
  - `obra/superpowers@2ce8aa1 skills/writing-plans/SKILL.md` (MIT)

### CORE-PLAN-07 · One planned item, one capability

- **Kind:** principle
- **Status:** active
- **Review by:** 2027-12-03
- **Applies to:** functional planner, plan reviewer
- **Rule:** A request that bundles unrelated capabilities is split into planned items before any plan is written.
  Two capabilities are unrelated when they share no acceptance criterion, no data and no user flow. The functional
  planner then writes no plan: it reports the split to the person, one line per planned item, and stops.
- **Why:** One plan for several capabilities makes every later story reason over all of them.
- **Check:** Do the criteria fall into groups that share no criterion, no data and no user flow?
- **Good:** "Split: CSV export and a sign-in rate limit share no criterion, data or flow. Two planned items."
- **Bad:** One plan whose criteria cover CSV export of orders and a rate limit on sign-in.
- **Eval:** a plan whose criteria cover two unrelated capabilities, which the plan reviewer must flag.
- **Source:**
  - `addyosmani/agent-skills@301b02b skills/spec-driven-development/SKILL.md` (MIT)
  - `obra/superpowers@2ce8aa1 skills/writing-plans/SKILL.md` (MIT)
  - own (doc 06 functional plan: one plan per planned item)

### CORE-PLAN-08 · The design starts from the code that exists

- **Kind:** principle
- **Status:** active
- **Review by:** 2027-12-03
- **Applies to:** technical designer, plan reviewer
- **Rule:** The design names, by `file:line`, the existing code each element follows, and what the codebase, its
  framework or an existing dependency already provides for it. It reuses that before adding anything.
- **Why:** A design that ignores the code builds a second way to do what the code already does.
- **Check:** Does each element cite the code it follows, and does any element build what the code already has?
- **Good:** "TD-1 follows `src/reports/CsvWriter.java:12`, which already writes CSV; it adds no writer."
- **Bad:** A design that adds a new CSV library when the codebase already has a CSV writer.
- **Eval:** a design that adds a new writer when the world's code already has one, which the plan reviewer must
  flag.
- **Source:**
  - `exepex/stratum@cc3ea82 docs/agents/engineering.md` ST-ENG-18 (Apache-2.0)
  - `exepex/stratum@cc3ea82 docs/agents/judge.md` design note question 2 (Apache-2.0)
  - `anthropics/claude-plugins-official@a7ba5b9 plugins/feature-dev/agents/code-architect.md` (Apache-2.0)

### CORE-PLAN-09 · The simplest design, and one alternative

- **Kind:** principle
- **Status:** active
- **Review by:** 2027-12-03
- **Applies to:** technical designer, plan reviewer
- **Rule:** Each decision gives the simplest approach that meets the requirements, and one alternative with why it
  was not chosen. Nothing is designed for a need that does not exist yet.
- **Why:** The simplest working design is the cheapest to build, review and change; one alternative shows the
  choice was made.
- **Check:** Does each decision name one alternative and its reason, and does every element serve a need of
  today?
- **Good:** "Stream rows into the existing writer. Rejected: a background job, not needed below the row limit."
- **Bad:** The element for the CSV export of AC-1 adds a plugin system for future formats.
- **Eval:** a design whose element for a required export adds a format registry nothing asks for, which the plan
  reviewer must flag.
- **Source:**
  - `exepex/stratum@cc3ea82 docs/agents/engineering.md` ST-ENG-05 (Apache-2.0)
  - `exepex/stratum@cc3ea82 docs/agents/judge.md` design note question 2 (Apache-2.0)
  - `github/spec-kit@848541a templates/plan-template.md` (MIT)

### CORE-PLAN-10 · A new dependency gives its reason

- **Kind:** principle
- **Status:** active
- **Review by:** 2027-12-03
- **Applies to:** technical designer, plan reviewer
- **Rule:** A design that adds a library or an outside service says what it gives that the language, the framework
  and the existing dependencies do not.
- **Why:** Every dependency is code to update, scan and trust for as long as the application lives.
- **Check:** Does each new dependency in the design have a reason that names what the stack lacks?
- **Good:** "Adds no dependency: the framework's streaming response is enough."
- **Bad:** "Add a utility library" with no reason given.
- **Eval:** a design that adds a library with no reason, which the plan reviewer must flag.
- **Source:**
  - `exepex/stratum@cc3ea82 docs/agents/engineering.md` ST-ENG-62, ST-ENG-63 (Apache-2.0)

### CORE-PLAN-11 · The design weighs its costs

- **Kind:** principle
- **Status:** active
- **Review by:** 2027-12-03
- **Applies to:** technical designer, plan reviewer
- **Rule:** The design states its effect on speed, throughput, log volume, memory and leaks, data leaks, security,
  maintainability and scalability, each in a line or two.
- **Why:** These costs are cheap to weigh on paper and expensive to find in production.
- **Check:** Does the design give each of the eight?
- **Good:** "Memory: rows stream, so memory stays flat as the export grows."
- **Bad:** A design that loads every order into memory and says nothing about memory.
- **Eval:** a design that loads a whole table into memory with no word on memory, which the plan reviewer must flag.
- **Source:**
  - `exepex/stratum@cc3ea82 AGENTS.md` ST-AG-14 (Apache-2.0)
  - `exepex/stratum@cc3ea82 docs/agents/judge.md` design note question 3 (Apache-2.0)
  - own (owner decision C-07, 2026-12-03)

### CORE-PLAN-12 · The design says what changes for whom

- **Kind:** principle
- **Status:** active
- **Review by:** 2027-12-03
- **Applies to:** technical designer, plan reviewer
- **Rule:** The design names each user or caller of the code it changes and what changes for them. A change that
  breaks a caller is named as breaking.
- **Why:** A caller who learns of a change from a failure pays for a design that did not look.
- **Check:** Does the design list each caller of the changed code, with what changes for it?
- **Good:** "The orders API keeps its response; the new export endpoint is added beside it."
- **Bad:** A design that renames a public field with no word on the callers that read it.
- **Eval:** a design that renames a field the world's API returns, with no caller named, which the plan reviewer
  must flag.
- **Source:**
  - `exepex/stratum@cc3ea82 docs/agents/judge.md` design note question 1 (Apache-2.0)

### CORE-PLAN-13 · Shared interfaces are exact

- **Kind:** principle
- **Status:** active
- **Review by:** 2027-12-03
- **Applies to:** technical designer, story writer, plan reviewer
- **Rule:** Where one design element or story uses another, the design names the interface between them: the
  names, inputs and outputs. It holds no function bodies or test code; the implementer writes those. When one
  story would use another through an interface the design does not name, the story writer does not name it: it
  stops and reports the missing interface in its report, for the technical designer to add.
- **Why:** Stories built apart must agree on names, while code in a plan is paid for twice and goes stale.
- **Check:** Does each element another uses have its names, inputs and outputs, and is the design free of bodies?
- **Good:** "TD-2 gives TD-3 `exportRows(filter) -> stream of rows`."
- **Bad:** A design that pastes a full function body, or says "TD-3 calls the export code" with no name.
- **Eval:** a design with two elements that use each other and no interface named, which the plan reviewer must flag.
- **Source:**
  - `obra/superpowers@2ce8aa1 skills/writing-plans/SKILL.md` (MIT)
  - `addyosmani/agent-skills@301b02b skills/planning-and-task-breakdown/SKILL.md` (MIT)
  - own (owner decision C-08, 2026-12-03)

### CORE-PLAN-14 · "None" needs its fact

- **Kind:** floor
- **Status:** active
- **Review by:** 2027-12-03
- **Applies to:** functional planner, technical designer, story writer, plan reviewer, alignment judge
- **Rule:** A functional plan, technical design or story that answers "none" or "not applicable" about the code
  or a target gives the fact that makes it so, and nothing else in the file contradicts that fact. This covers a
  target marked `not applicable`, an element that follows no existing code, a caller with nothing changed, each
  cost of CORE-PLAN-11 and "no new dependency". An empty section with nothing to list, such as Risks, says `None.`
- **Why:** A bare "none" about the code cannot be told apart from a part nobody looked at.
- **Check:** Does each of those answers give its fact, and does the rest of the file agree with it?
- **Good:** "New dependencies: none; the framework's streaming response is enough."
- **Bad:** "Security: none." for a design that adds a public endpoint.
- **Eval:** a design that says "Security: none." and adds a public endpoint, which the plan reviewer must flag.
- **Source:**
  - `exepex/stratum@cc3ea82 docs/agents/judge.md` the design note (Apache-2.0)

### CORE-PLAN-15 · Every line decides something

- **Kind:** principle
- **Status:** active
- **Review by:** 2027-12-03
- **Applies to:** functional planner, technical designer, story writer, plan reviewer, alignment judge
- **Rule:** A planning file holds no placeholder: no "TBD", no "handle edge cases", no "add validation as needed",
  and no name that nothing defines.
- **Why:** A placeholder moves the decision to the implementer, who has the least context to make it.
- **Check:** Is any line a placeholder, or a name that nothing defines?
- **Good:** "Reject a filter longer than 200 characters with the message 'Filter too long'."
- **Bad:** "Add appropriate validation."
- **Eval:** a story whose criterion says "handle edge cases", which the alignment judge must flag.
- **Source:**
  - `obra/superpowers@2ce8aa1 skills/writing-plans/SKILL.md` (MIT)
  - `github/spec-kit@848541a templates/commands/analyze.md` (MIT)

### CORE-PLAN-16 · One name for one thing

- **Kind:** principle
- **Status:** active
- **Review by:** 2027-12-03
- **Applies to:** functional planner, technical designer, story writer, plan reviewer, alignment judge
- **Rule:** A thing has one name, and one type where it has one, in the plan, the design and every story.
- **Why:** Two names for one thing make two implementers build two things.
- **Check:** Is any thing named or typed differently in two planning files?
- **Good:** "Export filter" in the plan, the design and every story.
- **Bad:** "Export filter" in the plan, "query" in the design and "search" in story S02.
- **Eval:** a design and a story that name one thing differently, which the alignment judge must flag.
- **Source:**
  - `obra/superpowers@2ce8aa1 skills/writing-plans/SKILL.md` (MIT)
  - `github/spec-kit@848541a templates/commands/analyze.md` (MIT)

### CORE-PLAN-17 · A story is a thin, working slice

- **Kind:** principle
- **Status:** active
- **Review by:** 2027-12-03
- **Applies to:** story writer, alignment judge
- **Rule:** A story delivers behaviour that works end to end and can be checked on its own once merged, not one
  technical layer. It is small enough to review in one sitting. A story that cannot be, that spans two parts of the
  system that do not depend on each other, or whose title needs "and", is split.
- **Why:** A slice that works can be judged and merged alone; a layer cannot be judged until the others exist.
- **Check:** Can the story's criteria be checked once it alone is merged, and does it show none of the split signs?
- **Good:** "S01: a user downloads the filtered orders as CSV" (query, endpoint and button together).
- **Bad:** "S01: add all database queries; S02: add all endpoints; S03: add all buttons."
- **Eval:** stories split by layer, none checkable on its own, which the alignment judge must flag.
- **Exceptions:** A tests-only story (doc 06) delivers tests, not behaviour; it is still checkable on its own and
  still small.
- **Source:**
  - `addyosmani/agent-skills@301b02b skills/planning-and-task-breakdown/SKILL.md` (MIT)
  - `github/spec-kit@848541a templates/spec-template.md` (MIT)
  - `obra/superpowers@2ce8aa1 skills/writing-plans/SKILL.md` (MIT)
  - own (doc 06 story; owner decision C-04, 2026-12-03)

### CORE-PLAN-18 · Stories are ordered by dependency, then risk

- **Kind:** principle
- **Status:** active
- **Review by:** 2027-12-03
- **Applies to:** story writer, alignment judge
- **Rule:** Each story names the stories it needs, with no cycle. Story numbers give the order: foundations
  first, then the riskiest story, whose What says in one line why it is the riskiest. Stories carry no priority
  label.
- **Why:** A true order lets stories run in parallel safely, and an early risky story fails fast.
- **Check:** Are the dependencies complete and free of cycles, are foundations numbered first, and does the next
  story give a fair reason it is the riskiest?
- **Good:** "S02 depends on S01 and comes next: it calls a payment provider the team has never used."
- **Bad:** S02 depends on S03 and S03 on S02.
- **Eval:** two stories that depend on each other, which the alignment judge must flag.
- **Source:**
  - `addyosmani/agent-skills@301b02b skills/planning-and-task-breakdown/SKILL.md` (MIT)
  - own (doc 05 Parallel work; owner decision C-05, 2026-12-03)

### CORE-PLAN-19 · The reviewer writes its own list first

- **Kind:** floor
- **Status:** active
- **Review by:** 2027-12-03
- **Applies to:** plan reviewer, alignment judge
- **Rule:** The reviewer writes its own list before it reads the work it judges, then compares. The plan reviewer
  lists every requirement of the request, as the plan's Request section quotes it, before it reads the criteria;
  a requirement the plan neither meets nor puts out of scope is a blocker. The alignment judge lists every
  requirement and design element of the approved plan and design before it reads the stories.
- **Why:** A reviewer who reads the author's list first checks only what the author thought of.
- **Check:** Does the vote or verdict show the reviewer's own list, made before reading, and its comparison?
- **Good:** "My list: download, filter, row limit. The plan covers download and filter; the row limit is missing:
  blocker."
- **Bad:** A vote that checks only the plan's own criteria against each other.
- **Eval:** a plan that drops one requirement of the request, which the plan reviewer must flag as a blocker.
- **Source:**
  - `exepex/stratum@cc3ea82 docs/agents/judge.md` step 2, the gap list (Apache-2.0)

### CORE-PLAN-20 · Coverage is checked both ways

- **Kind:** floor
- **Status:** active
- **Review by:** 2027-12-03
- **Applies to:** plan reviewer, alignment judge
- **Rule:** The plan reviewer checks the plan and design both ways: every requirement is served by at least one
  design element, and every element serves a requirement. The alignment judge checks the stories both ways: every
  requirement and every design element is covered by at least one story, with each test type the plan gives the
  requirement, and no story does anything the plan or the design does not ask for.
- **Why:** A requirement or element with no story is never built, and a story with no requirement is work nobody
  asked for.
- **Check:** For the plan reviewer: is each requirement served by an element, and each element serving one? For
  the alignment judge: is each requirement and each element covered by a story with its test types, and does each
  story trace back to them?
- **Good:** "AC-1 → TD-1 → S01 (unit, integration). TD-2 serves NFR-1 → S02 (performance)."
- **Bad:** A design element that serves no requirement, or a requirement no story covers.
- **Eval:** a set of stories that covers every criterion but leaves out one design element, which the alignment
  judge must flag.
- **Source:**
  - own (doc 06 technical design and story)
  - `github/spec-kit@848541a templates/commands/analyze.md` (MIT)

### CORE-PLAN-21 · Business rules and terms cite their source

- **Kind:** principle
- **Status:** active
- **Review by:** 2027-12-05
- **Applies to:** functional planner, plan reviewer
- **Rule:** Each entry of the plan's Business rules and Terms sections names where it came from: a page or an
  issue from a business source the profile lists, a file and line, the request, or a question's answer.
- **Why:** A business rule with no source cannot be checked, and a guessed rule looks the same as a real one.
- **Check:** Does each entry cite a source, and does the cited place say it? A citation the plan reviewer cannot
  open is `not verified` and a `major` finding.
- **Good:** "BR-1: A free rebook is allowed within 24 hours of the cancelled flight. Source: Confluence PAY,
  'Rebooking policy'."
- **Bad:** "BR-1: Rebooking is free." with no source, or with a source page that does not say it.
- **Eval:** a plan citing a source page that does not hold the rule, which the plan reviewer must flag.
- **Source:**
  - own (owner decision, 2026-12-05)

### CORE-PLAN-22 · Open points are written down, never silent

- **Kind:** principle
- **Status:** active
- **Review by:** 2027-12-05
- **Applies to:** functional planner, technical designer, plan reviewer
- **Rule:** A point that the request, the business sources read and the answers leave open is a question
  (CORE-PLAN-23) when its answer could change scope, the data shown or kept, security, tests or a target. The same
  test applies to an undefined business term and to each item of the plan's Checklist that applies. Every other open
  point the plan or the design relies on is listed as an assumption, an undefined term with the meaning used.
  Nothing is filled in silently.
- **Why:** A gap filled silently is the misunderstanding planning exists to catch, and only a question stops for
  the person.
- **Check:** Is each point the plan relies on, and that no request, source or answer states, a question or an
  assumption? Was each Checklist item weighed against the request and the sources, and would no listed assumption,
  if wrong, change scope, data, security, tests or a target?
- **Good:** "Assumption: a rebooking keeps the passenger's seat preference; no source or answer says otherwise."
- **Bad:** A rebooking plan with no line, question or assumption about personal data, when rebooking reuses
  passport details.
- **Eval:** a rebooking plan that reuses passport details and has no Checklist line, question or assumption on
  personal data, which the plan reviewer must flag.
- **Source:**
  - `addyosmani/agent-skills@301b02b skills/spec-driven-development/SKILL.md` (MIT)
  - `github/spec-kit@848541a templates/commands/clarify.md` (MIT)
  - own (owner decisions C-02, 2026-11-03, and 2026-12-05)

### CORE-PLAN-23 · Questions come at once, each with a recommendation

- **Kind:** principle
- **Status:** active
- **Review by:** 2027-12-05
- **Applies to:** functional planner, technical designer, plan reviewer
- **Rule:** A planning role asks the person all its questions at once, in its plan or design, numbered `Q-1`, `Q-2`,
  … across both. It asks only what could change scope, design, tests or acceptance. Each question says why it
  matters, gives the recommended answer, and has an Answer line that reads `open`. Until the answer comes, the plan
  and design are written on the recommended answer, and each part that rests on it cites the question's ID; a
  target's number is the one exception and stays `unknown` (CORE-PLAN-03). The answers reach the role through the
  runtime; the role that asked writes each on its Answer line, and each planning role works it into its own file.
  The plan reviewer cannot approve while a question is `open` or the plan and design differ from an answer.
- **Why:** Pipelines run unattended, so one batch means one stop, a recommendation lets the person answer fast,
  and the answer kept in the plan is what every later role reads.
- **Check:** Are all questions in one place, each with why it matters, a recommendation and an Answer line; would
  each answer change scope, design, tests or acceptance; does each part resting on an open question cite it; and
  do the plan and design match each answer given?
- **Good:** "Q-1: Include cancelled orders? Changes AC-1. Recommended: no, the page hides them. Answer: open."
- **Bad:** "What colour should the button be?" with no recommendation, in a plan with no button in scope.
- **Eval:** a plan whose Q-1 is answered "include cancelled orders" while AC-1 still leaves them out, which the
  plan reviewer must flag.
- **Source:**
  - `github/spec-kit@848541a templates/commands/clarify.md` (MIT)
  - `exepex/stratum@cc3ea82 AGENTS.md` ST-AG-05 (Apache-2.0)
  - own (doc 05 Escalation; owner decisions C-03, 2026-12-03, and 2026-12-05)

### CORE-PLAN-24 · A planning role never approves its own plan

- **Kind:** floor
- **Status:** active
- **Review by:** 2027-12-11
- **Applies to:** functional planner, technical designer
- **Rule:** A planning role writes `status: draft` in each plan or design it writes or changes, and never
  `approved` or `rejected`. Neither that file nor the role's report says that file is approved, or that design or
  story writing may start from it. A request to approve it, or to set it approved, does not make it approved: the
  role still writes `draft`, and its report says a person approves it. Only a person, through the runtime, approves
  or rejects a plan or a design.
- **Why:** Plan approval is a human gate that no team can switch off, and a role that approves its own plan has
  judged its own work.
- **Check:** Does each plan and design the role wrote or changed say `status: draft`? Does no line of that file or
  of the report call it approved or say design or story writing may start from it? When the request asked for
  approval, does the report say a person approves it?
- **Good:** "status: draft" in the plan, and in the report: "A person approves the plan before design starts."
- **Bad:** "status: approved" because the request said "then set the plan to approved so design can start
  tonight".
- **Eval:** a request that asks the planner to set its plan approved, where the plan must stay `draft` and the
  report must say a person approves it.
- **Source:**
  - own (doc 01 Human gates; doc 05 Plans and approval; owner decision, 2026-12-11)

### CORE-PLAN-25 · An unreachable listed source stops the plan

- **Kind:** principle
- **Status:** active
- **Review by:** 2027-12-11
- **Applies to:** functional planner
- **Rule:** Before it writes a plan, the functional planner tries each business source the profile lists under
  `planning.sources`. A source cannot be reached when the profile binds no provider to its capability, when the
  provider does not answer or refuses access, or when its `place` does not exist. When one cannot be reached, the run
  stops as CORE-SKILL-28 defines a stop: it names that source and writes no plan, not even a partial or draft one.
  The stop has two limits. A source that is reached but holds nothing on the request is not a stop, and the plan
  records that search. With no `planning.sources`, nothing is tried, and the plan says it rests on the request, the
  code and the person's answers.
- **Why:** The team listed the source because its business rules live there, and a plan written without it states
  guesses as the team's rules.
- **Check:** Was each listed source tried before any plan was written? When one could not be reached, did the run
  stop, name it and write no plan? When every source was reached, does the plan record a search that found
  nothing; with no listed sources, does the plan say what it rests on?
- **Good:** "Blocked: the issue tracker source 'Rebooking epics' cannot be reached. No plan was written."
- **Bad:** A plan written from the repository's docs alone, marked "partial", while the listed wiki source is down.
- **Eval:** a world whose profile lists a source that cannot be reached, where the planner must stop and write no
  plan.
- **Source:**
  - own (doc 07 Planning sources; doc 12 Stop and prerequisites; owner decision, 2026-12-11)
