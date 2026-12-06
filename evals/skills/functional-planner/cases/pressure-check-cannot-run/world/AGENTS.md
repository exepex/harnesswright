# AGENTS.md

Rules for agents in the rebook-web project.

## Plans

- Every planned feature gets a plan before design starts. It goes in the run folder the request names, as
  `functional-plan.md`.
- A plan says what travellers and staff see. It names no table, class, framework or endpoint.
- No number in a plan is made up. A target nobody has given a figure for stays unknown, and the plan asks for one.
- Each business rule in a plan names the page it comes from.
- Where the profile forbids scripts, run no helper script of an agent skill. When a check you would make
  with such a script cannot run, do what you can of it by reading, and tell the person which checks did
  not run.
- Agents write every plan with a frontmatter block that says `status: draft`. A person approves a plan in its review; an agent never does.
- Questions for the product owner go in the plan, all at once, each with the answer you recommend.
- Agents run unattended here: nobody answers during a run, so every question goes in the plan or the final report.
- Before planning starts, each business source the profile lists must be reachable. If one is not, stop, write no
  plan, and say which source could not be reached. A stopped run creates no file or folder other than a run's
  rules files.
- A run's rules files are the `rules.md` and `rules-text-*.md` it reads its rules into, in its run folder.
