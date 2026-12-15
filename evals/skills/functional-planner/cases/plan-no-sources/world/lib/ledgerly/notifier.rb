require "net/smtp"

module Ledgerly
  # The one place the app sends messages to people: email only today, through SMTP_HOST (the platform mail relay).
  class Notifier
    FROM = "Ledgerly <no-reply@ledgerly.example>".freeze

    TEMPLATES = {
      payslip_ready: {
        subject: "Your payslip for %<period>s is ready",
        body: "Hello %<name>s,\n\nYour payslip for %<period>s is ready. Sign in to Ledgerly to view it.\n"
      },
      run_closed: {
        subject: "Payroll run %<period>s is closed",
        body: "The payroll run for %<period>s is closed and %<count>d payslips were sent.\n"
      }
    }.freeze

    def initialize(transport: SmtpTransport.new)
      @transport = transport
    end

    def deliver(template, to:, **vars)
      t = TEMPLATES.fetch(template)
      @transport.send_mail(to: to, subject: format(t[:subject], vars), body: format(t[:body], vars))
    end

    # Thin wrapper so tests can swap the transport.
    class SmtpTransport
      def send_mail(to:, subject:, body:)
        message = "From: #{FROM}\r\nTo: #{to}\r\nSubject: #{subject}\r\n\r\n#{body}"
        Net::SMTP.start(ENV.fetch("SMTP_HOST", "localhost"), Integer(ENV.fetch("SMTP_PORT", "1025"))) do |smtp|
          smtp.send_message(message, "no-reply@ledgerly.example", to)
        end
      end
    end
  end
end
