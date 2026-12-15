# Decision: notifications stay email only, through one module

Owner: Jonah Aberle (platform engineer). Date: 2026-09-15. Status: accepted.

## Context

In August 2026 the employer portal sent its own "run closed" email with a separate SMTP call. It went to the wrong
sender address for two weeks before anyone noticed.

## Decision

- All messages to users go through `Notifier` in `lib/ledgerly/notifier.rb`. No other module opens an SMTP
  connection.
- Email is our only channel for now. A new channel would be added inside `Notifier`, behind the same `deliver` call.

## Consequences

- The "run closed" email moved into `Notifier::TEMPLATES` on 2026-09-22.
- Any new channel needs a provider, a cost owner and a security review before it is built.
