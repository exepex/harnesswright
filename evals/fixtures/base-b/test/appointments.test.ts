import { book, cancelByClinic, cancelByOwner, BookingError } from '../src/appointments';
import { Db, AppointmentRow } from '../src/db';

function fakeDb(rows: AppointmentRow[] = []): Db & { callBacks: string[] } {
  const callBacks: string[] = [];
  return {
    callBacks,
    async findAppointment(id) {
      return rows.find((r) => r.id === id) ?? null;
    },
    async setStatus(id, status) {
      const row = rows.find((r) => r.id === id);
      if (row) row.status = status;
    },
    async insertAppointment(row) {
      const created = { ...row, id: `a${rows.length + 1}`, status: 'booked' as const };
      rows.push(created);
      return created;
    },
    async queueCallBack(appointmentId) {
      callBacks.push(appointmentId);
    },
  };
}

const now = new Date('2026-12-01T09:00:00Z');
const base = { clinicId: 'riverside', petId: 'p1', ownerId: 'o1' };

describe('book', () => {
  it('books an online type with enough notice', async () => {
    const startsAt = new Date('2026-12-02T10:00:00Z');
    const appt = await book(fakeDb(), { ...base, type: 'vaccination', startsAt }, now);
    expect(appt.status).toBe('booked');
  });

  it('refuses a type that is phone-only', async () => {
    await expect(
      book(fakeDb(), { ...base, type: 'dental', startsAt: new Date('2026-12-02T10:00:00Z') }, now),
    ).rejects.toThrow(BookingError);
  });

  it('refuses a slot inside the notice period', async () => {
    await expect(
      book(fakeDb(), { ...base, type: 'vaccination', startsAt: new Date('2026-12-01T10:00:00Z') }, now),
    ).rejects.toThrow(/notice/);
  });
});

describe('cancel', () => {
  const row = (): AppointmentRow => ({
    id: 'x1', clinic_id: 'riverside', pet_id: 'p1', owner_id: 'o1', type: 'vaccination',
    starts_at: new Date('2026-12-03T10:00:00Z'), status: 'booked',
  });

  it('lets the owner cancel their own appointment', async () => {
    const r = row();
    await cancelByOwner(fakeDb([r]), 'x1', 'o1');
    expect(r.status).toBe('cancelled_by_owner');
  });

  it('queues a call-back when the clinic cancels', async () => {
    const r = row();
    const db = fakeDb([r]);
    await cancelByClinic(db, 'x1', 'vet off sick');
    expect(r.status).toBe('cancelled_by_clinic');
    expect(db.callBacks).toEqual(['x1']);
  });
});
