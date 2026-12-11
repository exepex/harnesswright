require "test_helper"

class NotifierTest < Minitest::Test
  def test_payslip_ready_email
    transport = FakeTransport.new
    Ledgerly::Notifier.new(transport: transport)
                      .deliver(:payslip_ready, to: "ada@example.test", name: "Ada", period: "2026-11")

    mail = transport.sent.first
    assert_equal "ada@example.test", mail[:to]
    assert_equal "Your payslip for 2026-11 is ready", mail[:subject]
  end
end
