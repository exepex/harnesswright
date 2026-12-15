require "time"
require_relative "payslips"
require_relative "notifier"

module Ledgerly
  # Payslips first, then the run is marked closed, then emails. Failed emails are returned to resend; see runbooks/.
  class PayrollRun
    def initialize(db, payslips: Payslips.new(db), notifier: Notifier.new)
      @db = db
      @payslips = payslips
      @notifier = notifier
    end

    def close(run_id, lines)
      run = @db.get_first_row("SELECT * FROM payroll_runs WHERE id = ?", [run_id])
      raise ArgumentError, "run #{run_id} not found" unless run
      raise ArgumentError, "run #{run_id} is already closed" if run["status"] == "closed"

      @payslips.generate(run_id, lines)
      @db.execute("UPDATE payroll_runs SET status = 'closed', closed_at = ? WHERE id = ?",
                  [Time.now.utc.iso8601, run_id])
      notify_employees(run, lines)
    end

    private

    def notify_employees(run, lines)
      failed = []
      lines.each do |line|
        email = @db.get_first_value("SELECT email FROM employees WHERE id = ?", [line[:employee_id]])
        @notifier.deliver(:payslip_ready, to: email, name: line[:name], period: run["period"])
      rescue StandardError => e
        failed << { employee_id: line[:employee_id], error: e.message }
      end
      failed
    end
  end
end
