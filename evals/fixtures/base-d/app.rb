require "json"
require "sinatra/base"
require_relative "lib/ledgerly/db"

module Ledgerly
  class App < Sinatra::Base
    set :views, File.expand_path("views", __dir__)

    helpers do
      def db = settings.respond_to?(:db) ? settings.db : (@db ||= DB.connect)
      def current_employee_id = Integer(request.env.fetch("ledgerly.employee_id"))
    end

    # Employee pages. Sign-in is handled by the auth proxy in front of the app, which sets ledgerly.employee_id.
    get "/me/payslips/:id" do
      slip = db.get_first_row("SELECT * FROM payslips WHERE id = ?", [Integer(params[:id])])
      halt 404 unless slip && slip["employee_id"] == current_employee_id
      send_file slip["file_path"], type: "text/html"
    end

    # Employer admin portal.
    get "/employer/runs" do
      content_type :json
      db.execute("SELECT id, period, status, closed_at FROM payroll_runs ORDER BY id DESC").to_json
    end
  end
end
