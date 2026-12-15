# Runbook: payroll run day

Owner: Kwame Ellery (operations lead). Last reviewed: 2026-11-28.

Most employers pay on the 25th. Runs close between the 23rd and the 25th, and almost all of them on the 25th
between 06:00 and 10:00 UK time. The on-call engineer for payroll week is on the rota in the team calendar.

## Before the week

1. Check the release freeze is in place: no release from the 23rd to the 27th.
2. Check free space on the encrypted payslip volume (`PAYSLIP_ROOT`). Each run adds about 40 KB per employee.
   Raise a platform ticket if less than 20% is free.
3. Send a test message through the mail relay from staging and confirm it arrives.

## During a run

A run closes in `PayrollRun#close`: it writes payslips, marks the run closed, then emails each employee through
`Notifier`. Watch the app log for errors raised from `PayrollRun` and `Notifier`.

- **Run fails before it is marked closed.** Nothing was sent. Delete the run's rows in `payslips` and its folder
  under `PAYSLIP_ROOT`, fix the cause, and close the run again.
- **Run closed, some emails failed.** `close` returned the failed employee IDs. Once the relay is healthy, resend
  each with `Notifier#deliver(:payslip_ready, ...)` from
  `irb -r ./app.rb -r ./lib/ledgerly/notifier.rb` on the app host. Never reopen the run.
- **Mail relay down.** Page Jonah Aberle (notifications owner). Employees can still see payslips once signed in;
  post a banner in the employer portal.
- **Payslip shows wrong figures.** Stop. Figures come from `ledgerly-engine`. Page Marta Quensel and do not
  regenerate files by hand.
- **Payslip volume full.** Page the platform on-call. Never delete payslip files: they are kept for 6 years.

## Telling people

- Employers: banner in the admin portal, set by Selin Varga or the on-call engineer.
- Employees: no channel other than email today. If email is down, employers are asked to tell their staff.
- There is no public status page. Support (Hana Ostrowska) answers incoming questions from a shared reply.

## After the run

Write a short note in `#payroll-week` with run count, failures and resends. Incidents get a review within 5
working days, owned by Kwame Ellery.
