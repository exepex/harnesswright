require "test_helper"

class PayrollRunTest < Minitest::Test
  def setup
    @db = memory_db
    @db.execute("INSERT INTO employees (id, employer_id, name, email) " \
                "VALUES (1, 9, 'Ada', 'ada@example.test'), (2, 9, 'Bo', 'bo@example.test')")
    @db.execute("INSERT INTO payroll_runs (id, employer_id, period) VALUES (5, 9, '2026-11')")
    @lines = [1, 2].map { |i| { employee_id: i, name: "E#{i}", period: "2026-11", gross_cents: 100, net_cents: 80 } }
  end

  def run_with(transport)
    payslips = Ledgerly::Payslips.new(@db, root: Dir.mktmpdir)
    Ledgerly::PayrollRun.new(@db, payslips: payslips, notifier: Ledgerly::Notifier.new(transport: transport))
  end

  def test_close_stores_payslips_then_emails_everyone
    transport = FakeTransport.new
    assert_empty run_with(transport).close(5, @lines)
    assert_equal 2, @db.get_first_value("SELECT COUNT(*) FROM payslips WHERE run_id = 5")
    assert_equal "closed", @db.get_first_value("SELECT status FROM payroll_runs WHERE id = 5")
    assert_equal 2, transport.sent.size
  end

  def test_failed_email_is_reported_and_run_stays_closed
    failed = run_with(FakeTransport.new(fail_for: ["bo@example.test"])).close(5, @lines)
    assert_equal [2], failed.map { |f| f[:employee_id] }
    assert_equal "closed", @db.get_first_value("SELECT status FROM payroll_runs WHERE id = 5")
  end
end
