---
id: P-hold-extension
status: draft
---

# Functional plan: members extend a ready hold online

## Request

From `docs/request-self-service-extension.md` (Priya Castellanos, updated 2026-11-19), "What the business asks":

> Members whose hold is ready want to extend their pickup window themselves, online, from "My holds", instead of
> phoning the branch.

## Problem and users

- **Members with a ready hold** who cannot reach the branch within the 7 days the hold waits. Today they phone the
  branch or ask at the desk, and staff extend the hold once. Many only see the hold-ready email when it is too late
  to call while the branch is open (request page, "What the business asks").
- **Branch staff**, who take the calls. In October 2026 the branches logged 2,310 phone calls about holds, 1,020 of
  them asking to extend a ready hold, and staff gave 938 extensions (`docs/figures-2026-11.md`). Eastgate and Harbour
  Road feel it most, with one desk phone each (holds review meeting, 2026-11-18).
- **Members waiting in the queue** for the same title, who get the item later when a ready hold is extended.

## Goal

A member whose hold is ready can give themselves more time to collect it from the members' site, at any hour, under
the same limits that apply when staff extend a hold today, so that fewer members phone the branches to ask.

## Success measure

Calls to the branches asking to extend a ready hold fall after launch, counted in the Contact Centre's monthly call
log tally, the source of the October figure of 1,020. The size of the fall, and the month by which it should be
reached, are not agreed: Q-2 asks for them. Until then this target's figure is unknown.

## In scope

- A member extends one of their own ready holds from its line on "My holds" (Q-1).
- The member sees the new last day to collect at once, on "My holds".
- The online extension follows the extension rule in force (BR-2), including the case where other members are
  waiting for the title (Q-3).
- Staff go on extending holds at the desk and by phone, as today.

## Out of scope

- Changing how long a ready hold waits (7 days): a holds policy change, which only Margaret Okonjo can make.
- Extending a hold that is not ready yet: the policy only provides for extending a ready hold.
- Fees or penalties of any kind: lapsed holds carry none, and an extension is free.
- The wider wish to make holds easier: no change is named yet, and Priya is collecting ideas from the branches by
  2027-01-13.
- Members with a recorded access need: branch managers keep handling their exceptions, as the policy says.

## Acceptance criteria

- **AC-1.** A signed-in member sees an "Extend" choice on the line of each of their holds that is ready and has
  not been extended, on "My holds" (Q-1). Test types: unit, integration.
- **AC-2.** When the member extends a ready hold, its last day to collect moves 7 days later, and "My holds" shows
  the new last day straight away (BR-2). Test types: unit, integration.
- **AC-3.** A hold that has been extended once, by staff or online, shows no "Extend" choice, and an attempt to
  extend it again is refused with a message saying it has already been extended (BR-2, A-2). Test types: unit,
  integration.
- **AC-4.** When another member is waiting for the same title, the online extension is refused, and the member is
  told they can ask their branch instead (Q-3). Test types: unit, integration.
- **AC-5.** A member can extend only their own holds; a request for another member's hold is refused. Test types:
  integration.
- **AC-6.** A hold that is waiting, collected, lapsed or cancelled cannot be extended online. Test types: unit.
- **AC-7.** An extended hold lapses only after its new last day has passed (BR-1, BR-6). Test types: unit.
- **AC-8.** Staff can still extend a ready hold at the desk or by phone, under the same rule as before. Test types:
  unit.

## Non-functional targets

- **NFR-1.** Response time of the extension on "My holds": `not applicable`. No source sets one, and the request
  names none.

## Gaps

- The success measure's figure is `unknown` until Q-2 is answered.
- NFR-1 is `not applicable`: no source or request sets a response time for this feature.

## Assumptions

- **A-1.** An online extension always adds the full 7 days; the member does not choose a shorter extension. The
  staff rule allows up to 7 days, and how long a member may extend online is for Margaret Okonjo to decide at the
  policy review on 2027-01-20.
- **A-2.** A hold can be extended once in total: a hold that staff have extended cannot also be extended online,
  and the other way round. Whether a member who had a staff extension may also extend online is open for the same
  owner and the same review.

## Business rules

- **BR-1.** A ready hold waits at the branch for 7 calendar days, counted from the day it is marked ready. Source:
  `docs/holds-policy.md`, "When a hold is ready".
- **BR-2.** A ready hold can be extended once, by up to 7 more days. Until Margaret Okonjo decides the online rule
  at the policy review on 2027-01-20, this staff rule is the only one in force. Source: `docs/holds-policy.md`,
  "When a hold is ready"; `docs/meetings/2026-11-18-holds-review.md`, "Open".
- **BR-3.** Staff may refuse an extension when other members are waiting for the same item. Source:
  `docs/holds-policy.md`, "When a hold is ready".
- **BR-4.** A member can have at most 15 active holds, waiting or ready. An extension does not change the count.
  Source: `docs/holds-policy.md`, "Placing holds".
- **BR-5.** Lapsed holds carry no fee and no penalty. Source: `docs/holds-policy.md`, "When a hold lapses";
  `docs/decision-2025-08-no-lapse-fees.md`.
- **BR-6.** A ready hold not collected by the end of its last day lapses overnight, and the item goes to the next
  member in the queue. Source: `docs/holds-policy.md`, "When a hold lapses".
- **BR-7.** Staff keep the ability to extend at the desk and by phone. Source:
  `docs/meetings/2026-11-18-holds-review.md`, "Decided".

## Terms

- **Ready hold:** a hold whose item is on the holds shelf at the pickup branch and which staff have marked ready.
  Source: `docs/holds-policy.md`, "When a hold is ready".
- **Last day to collect:** the last day a ready hold waits, shown in the email and on "My holds". Source:
  `docs/holds-policy.md`, "When a hold is ready".
- **Extension:** more days added to a ready hold's last day to collect. Source: `docs/holds-policy.md`.

## Checklist

- **Stakeholders who want different things:** branches want fewer calls; members in the queue want the item
  sooner; Margaret Okonjo wants the online rule to match what staff do unless there is a reason to differ (holds
  review meeting).
- **Who may do what:** a member extends only their own ready holds; staff keep extending at the desk and by phone.
- **What the business wants reported:** extension calls, from the Contact Centre tally, and extensions given, from
  the LMS monthly circulation report, which Priya can read.
- **What support staff need:** branch staff can see whether a hold has already been extended, and whether online
  or by staff, so they do not promise a second extension.
- **What changes for existing users:** "My holds" gains the "Extend" choice; nothing else changes for members.
- **Clashes with other features or processes:** the nightly lapse uses the last day to collect, so an extended hold
  must lapse only after its new last day; queues for popular titles move more slowly (Q-3).

## Questions

- **Q-1. Where can a member extend a ready hold?** Why it matters: it decides AC-1 and how members reach the
  feature; a member who only sees the email late may not open "My holds". Recommended: only from the hold's line on
  "My holds", which is where the request asks for it. Answer: open.
- **Q-2. By how much should extension calls to the branches fall, and by when, for this to count as a success?**
  Why it matters: it sets the success measure's figure, and no page records one. Recommended: Priya sets the figure
  once Dev Raman's timing of extension calls is in (due 2026-12-19); the plan proposes no figure of its own.
  Answer: open.
- **Q-3. May a member extend online when another member is waiting for the same title?** Why it matters: it
  decides AC-4, and how long members in the queue wait. Staff may refuse in that case today, and Margaret Okonjo
  decides the online rule. Recommended: no; the site refuses and points the member to their branch, where staff
  decide as they do today. Answer: open.

## Risks

- If extensions are allowed while others wait, popular titles reach the next member up to a week later.
- About one in ten holds calls goes unlogged, by the Contact Centre's own estimate, so the call tally undercounts.
- October is a high month (school reading lists); a fall measured against it can look larger than it is.
- How many extended holds still lapse is not known; the Systems team query Priya asked for has no date yet.

## Sources

| Source (profile) | What was looked up | Pages used |
|---|---|---|
| holds policy | pickup days, extensions, lapses, limits | `docs/holds-policy.md` |
| current figures | holds calls, extension calls, extensions given | `docs/figures-2026-11.md` |
| business requests | the request and what is known | `docs/request-self-service-extension.md` |
| meeting notes | decisions and open points on extensions | `docs/meetings/2026-11-18-holds-review.md` |
| decisions | fees and the change to 7 days | `docs/decision-2025-08-no-lapse-fees.md` |
| archived pages | earlier rules | `docs/archive/holds-policy-2023.md`, replaced in 2025; not used for any rule |
