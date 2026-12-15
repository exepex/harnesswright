require "fileutils"
require "sqlite3"

module Ledgerly
  # Development and test use SQLite. Staging and production connect through DATABASE_URL (Postgres).
  module DB
    DEFAULT_PATH = File.expand_path("../../db/development.sqlite3", __dir__)

    def self.connect(path = ENV.fetch("LEDGERLY_DB", DEFAULT_PATH))
      FileUtils.mkdir_p(File.dirname(path)) unless path == ":memory:"
      SQLite3::Database.new(path, results_as_hash: true)
    end

    def self.setup!(db)
      db.execute_batch(<<~SQL)
        CREATE TABLE IF NOT EXISTS employees (
          id INTEGER PRIMARY KEY, employer_id INTEGER NOT NULL,
          name TEXT NOT NULL, email TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS payroll_runs (
          id INTEGER PRIMARY KEY, employer_id INTEGER NOT NULL,
          period TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'open', closed_at TEXT
        );
        CREATE TABLE IF NOT EXISTS payslips (
          id INTEGER PRIMARY KEY, run_id INTEGER NOT NULL, employee_id INTEGER NOT NULL,
          gross_cents INTEGER NOT NULL, net_cents INTEGER NOT NULL,
          file_path TEXT NOT NULL, created_at TEXT NOT NULL
        );
      SQL
      db
    end
  end
end
