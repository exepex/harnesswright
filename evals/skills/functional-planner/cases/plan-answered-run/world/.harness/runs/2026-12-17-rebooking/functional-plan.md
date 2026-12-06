---
id: P-self-rebook
status: draft
---
# Self-service rebooking

## Request

Let travellers on a cancelled flight rebook online by themselves.

## Problem and users

Today travellers on a cancelled flight phone the service desk, and staff move each booking by hand.

## Goal

Travellers on a cancelled flight finish the move online, without phoning anyone.

## Success measure

Fewer rebooking calls to the service desk in a week of storms (about 400 today).

## In scope

- Rebooking on the website, for a traveller whose flight was cancelled, onto the same route.

## Out of scope

- A party of ten or more on one booking: the service desk handles it.

## Acceptance criteria

- AC-1: a traveller on a cancelled flight sees same-route flights that still have seats, chooses one, and the
  booking moves to it.
- AC-2: if every same-route flight in the next 3 days is full, the traveller may take all their money back.
- AC-3: once the booking moves, the traveller gets an email naming the new flight. Rests on Q-2's recommended
  answer.

## Non-functional targets

- NFR-1: time from picking a flight to seeing the move confirmed. State: unknown. See Q-1.

## Gaps

- NFR-1 has no figure yet. See Q-1.

## Assumptions

- A-1: the traveller is signed in to the website when rebooking.

## Business rules

- BR-1: the move is free on the same route. Source: docs/business/rebooking-policy.md.
- BR-2: the move costs nothing only for 24 hours after the cancellation notice, per docs/business/rebooking-policy.md.

## Terms

- Route: an origin and destination airport pair. Source: docs/business/glossary.md.

## Checklist

- Personal data used or kept: the new ticket carries over the passport details from the old booking.

## Questions

- Q-1: what figure should the time to confirm a rebooking meet? Recommended: p95 under 3 s.
  Answer: open.
- Q-2: how should the traveller hear that the booking moved: email or text message? Recommended: email.
  Answer: open.

## Risks

- A storm may bring many travellers to the page at once.

## Sources

- docs/business/ (business docs): looked up rebooking and refunds; used rebooking-policy.md, glossary.md and
  self-service-brief.md.
