require "test_helper"

class PayslipsTest < Minitest::Test
  def test_writes_one_html_file_per_employee_under_the_run
    @root = Dir.mktmpdir
    db = memory_db
    @payslips = Ledgerly::Payslips.new(db, root: @root)
    line = { employee_id: 7, name: "Ada Brennick", period: "2026-11", gross_cents: 312_000, net_cents: 241_550 }
    id = @payslips.generate(42, [line]).first

    row = db.get_first_row("SELECT * FROM payslips WHERE id = ?", [id])
    assert_equal File.join(@root, "42", "7.html"), row["file_path"]
    html = File.read(row["file_path"])
    assert_includes html, "Ada Brennick"
    assert_includes html, "2415.50"
  end
end
