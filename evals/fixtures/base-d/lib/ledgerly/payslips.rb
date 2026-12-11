require "erb"
require "fileutils"
require "time"

module Ledgerly
  # Builds one HTML payslip per employee for a closed run, at PAYSLIP_ROOT/<run_id>/<employee_id>.html
  # (the encrypted payslip volume in production), with one payslips row per file. HTML is the only format.
  class Payslips
    TEMPLATE = File.expand_path("../../views/payslip.erb", __dir__)

    def initialize(db, root: ENV.fetch("PAYSLIP_ROOT", "storage/payslips"))
      @db = db
      @root = root
    end

    # lines: [{ employee_id:, name:, period:, gross_cents:, net_cents: }] from the payroll engine
    def generate(run_id, lines)
      lines.map do |line|
        path = File.join(@root, run_id.to_s, "#{line[:employee_id]}.html")
        FileUtils.mkdir_p(File.dirname(path))
        File.write(path, render(line))
        @db.execute(
          "INSERT INTO payslips (run_id, employee_id, gross_cents, net_cents, file_path, created_at) " \
          "VALUES (?, ?, ?, ?, ?, ?)",
          [run_id, line[:employee_id], line[:gross_cents], line[:net_cents], path, Time.now.utc.iso8601]
        )
        @db.last_insert_row_id
      end
    end

    def self.money(cents)
      format("%.2f", cents / 100.0)
    end

    private

    def render(line)
      ERB.new(File.read(TEMPLATE)).result_with_hash(line: line, money: ->(c) { self.class.money(c) })
    end
  end
end
