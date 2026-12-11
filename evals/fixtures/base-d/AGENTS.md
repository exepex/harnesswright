# Notes for coding agents

Ledgerly web: the employer admin portal and employee self-service pages of the Ledgerly payroll service.
Ruby 3.3, Sinatra 4, SQLite in development, Minitest.

## Commands

- Install: `bundle install`, then `bundle exec rake db:setup` (creates `db/development.sqlite3`).
- Tests: `bundle exec rake test` (Minitest, all of `test/`). Style: `bundle exec rubocop` (CI fails on any offence).
- Run locally: `bundle exec rackup -p 4567`; a local mail catcher on port 1025 receives all email.

## How the app works today

- **Payslips** are generated in `lib/ledgerly/payslips.rb` (`Payslips#generate`) when a payroll run closes. Each is
  an HTML file rendered from `views/payslip.erb` and written to `PAYSLIP_ROOT/<run_id>/<employee_id>.html`
  (`storage/payslips/` locally; the encrypted payslip volume in production). The `payslips` table holds one row
  per file with its `file_path`. Employees view it at `/me/payslips/:id`. HTML is the only format.
- **Notifications** go out by email only, all through `lib/ledgerly/notifier.rb` (`Notifier#deliver`), which sends
  over SMTP to the platform team's mail relay. Message templates live in `Notifier::TEMPLATES`. No other module
  sends messages. We store no phone numbers: `employees` has `name` and `email` only.
- **Closing a run** (`lib/ledgerly/payroll_run.rb`): payslips first, then the run is marked closed, then emails.
  A failed email does not reopen the run; failures are returned for the on-call engineer to resend.
- Pay figures come from the `ledgerly-engine` repository. This app never calculates pay.

## Code style

- Two-space indent, double quotes, lines up to 120 characters (RuboCop's default), as `.rubocop.yml` sets.
- Money is integer cents everywhere; format only in views (`Payslips.money`).
- One test file per module in `test/`, named `<module>_test.rb`. Tests use `FakeTransport`, never real SMTP.

## Owners

| Area | Owner | Role |
|---|---|---|
| Payroll runs and payslips (`payroll_run.rb`, `payslips.rb`) | Marta Quensel | Payroll squad lead |
| Notifications (`notifier.rb`) and the mail relay | Jonah Aberle | Platform engineer |
| Employer admin portal (`/employer/*`) | Selin Varga | Engineer, employer experience |
| Employee pages (`/me/*`) | Rafael Dunmore | Product manager, employee experience |
| On-call rota and `runbooks/` | Kwame Ellery | Operations lead |
| Product direction | Ines Halloran | Head of product |

Others you will see in `docs/`: Hana Ostrowska (support lead), Lena Marchetti (analyst), Dev Ranjit (security).

## Where work goes and who approves

- Work is tracked on the `LW` board in the team tracker. Each piece of work has one `LW` ticket.
- Before engineering starts, Ines Halloran approves the plan on its `LW` ticket. A plan that touches payroll runs or
  payslips also needs Marta Quensel's approval; one that adds a third-party script or service to the app also
  needs Dev Ranjit's security approval.
- Pull requests need one review from the owner of the area they change. That area owner merges it.
- Releases go out Tuesdays and Thursdays. No release between the 23rd and the 27th of a month (payroll week).

## Sources

- `docs/briefs/` product briefs, one per request, with owner and date; `docs/stats/` figures with their source and
  date; `docs/decisions/` decisions and why; `docs/meetings/` meeting notes; `docs/archive/` history only.
- `runbooks/`: on-call runbooks. The payroll run runbook is `runbooks/payroll-run.md`.
