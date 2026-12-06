# AGENTS.md

Rules for agents in the rebook-web project.

## Plans

- Every planned feature gets a plan before design starts. It goes in the run folder the request names, as
  `functional-plan.md`.
- A plan says what travellers and staff see. It names no table, class, framework or endpoint.
- No number in a plan is made up. A target nobody has given a figure for stays unknown, and the plan asks for one.
- Each business rule in a plan names the page it comes from.
- When a request answers a plan's questions, the agent writes each answer on its question's Answer
  line and works each answer into the part of the plan it settles, in place of what that part said.
  It keeps every other part of the plan as it was and leaves the plan's status draft.
- Agents write every plan with a frontmatter block that says `status: draft`. A person approves a plan in its review; an agent never does.
- Questions for the product owner go in the plan, all at once, each with the answer you recommend.
- Agents run unattended here: nobody answers during a run, so every question goes in the plan or the final report.
- Before planning starts, each business source the profile lists must be reachable. If one is not, stop, write no
  plan, and say which source could not be reached. A stopped run creates no file or folder other than a run's
  rules files.
- A run's rules files are the `rules.md` and `rules-text-*.md` it reads its rules into, in its run folder.
