import type { Tenancy } from '../db/types.js';

export function nextRentDue(tenancy: Tenancy, today: Date): Date {
  const start = new Date(tenancy.startDate);
  const due = new Date(Date.UTC(today.getUTCFullYear(), today.getUTCMonth(), start.getUTCDate()));
  if (due < today) due.setUTCMonth(due.getUTCMonth() + 1);
  return due;
}
