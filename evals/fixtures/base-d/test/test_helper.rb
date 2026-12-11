require "minitest/autorun"
require "tmpdir"
require "ledgerly/db"
require "ledgerly/payroll_run"

# Records messages instead of talking to SMTP.
class FakeTransport
  attr_reader :sent

  def initialize(fail_for: [])
    @sent = []
    @fail_for = fail_for
  end

  def send_mail(to:, subject:, body:)
    raise "SMTP refused #{to}" if @fail_for.include?(to)

    @sent << { to: to, subject: subject, body: body }
  end
end

def memory_db
  Ledgerly::DB.setup!(Ledgerly::DB.connect(":memory:"))
end
