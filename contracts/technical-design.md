---
id: D-<item>
plan: P-<item>
status: draft               # draft | approved | rejected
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

- [<decision>](decisions/<decision>.md)

## Assumptions

- <a fact the design relies on that the plan does not state>

## Questions

- <the question>? <why it matters>. Recommended: <answer>.

## Risks

- <risk>
