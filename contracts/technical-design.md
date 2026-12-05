---
id: D-<item>
plan: P-<item>
status: draft               # draft | approved | rejected; a role writes only draft (doc 05)
---

## Approach

<one paragraph>

## Design elements

### TD-1

- **Element:** <what it is and does>
- **Serves:** [<AC or NFR ID>]
- **Follows:** <`file:line` of the existing code it follows, or none with its fact>
- **Interface:** <names, inputs and outputs>  <!-- only when another element or story uses it -->

## Callers

- <a user or caller of the changed code>: <what changes for it, or nothing>

## Costs

- **Speed:** <effect>
- **Throughput:** <effect>
- **Log volume:** <effect>
- **Memory and leaks:** <effect>
- **Data leaks:** <effect>
- **Security:** <effect>
- **Maintainability:** <effect>
- **Scalability:** <effect>

## Test data

### <test type>

- **Shape:** <the fields and how they relate>
- **Volume:** <how much>
- **Sensitive fields:** <fields, or none>

## Decisions

<!-- at tier 3, each decision is a link instead: [<decision>](decisions/<decision>.md) -->
- <decision>. Alternative: <one alternative>, not chosen because <reason>.
- <new dependency>: <what it gives that the stack does not>  <!-- only when the design adds one -->

## Assumptions

- <a fact the design relies on that the plan does not state>

## Questions

<!-- numbered on from the plan's last question -->
### Q-1

- **Question:** <the question>?
- **Why it matters:** <what it changes>
- **Recommended:** <answer>
- **Answer:** open <!-- once answered: the answer, quoted, with a link to the review or comment -->

## Risks

- <risk>
