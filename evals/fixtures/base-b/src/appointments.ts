import { Db, AppointmentRow } from './db';

// Appointment types owners may book online. Source: handbook/booking-rules.md, "Online booking".
export const ONLINE_TYPES = ['vaccination', 'health-check', 'nail-clip', 'post-op-check'] as const;
export type OnlineType = (typeof ONLINE_TYPES)[number];

// Minimum notice for an online booking, in hours. Source: handbook/booking-rules.md, "Notice periods".
export const MIN_NOTICE_HOURS = 2;

export class BookingError extends Error {}

export function isOnlineType(type: string): type is OnlineType {
  return (ONLINE_TYPES as readonly string[]).includes(type);
}

export async function book(
  db: Db,
  req: { clinicId: string; petId: string; ownerId: string; type: string; startsAt: Date },
  now: Date = new Date(),
): Promise<AppointmentRow> {
  if (!isOnlineType(req.type)) {
    throw new BookingError(`"${req.type}" cannot be booked online; please call the clinic`);
  }
  const hoursAhead = (req.startsAt.getTime() - now.getTime()) / 3_600_000;
  if (hoursAhead < MIN_NOTICE_HOURS) {
    throw new BookingError(`online bookings need at least ${MIN_NOTICE_HOURS} hours notice`);
  }
  return db.insertAppointment({
    clinic_id: req.clinicId,
    pet_id: req.petId,
    owner_id: req.ownerId,
    type: req.type,
    starts_at: req.startsAt,
  });
}

export async function cancelByOwner(db: Db, id: string, ownerId: string): Promise<void> {
  const appt = await db.findAppointment(id);
  if (!appt || appt.owner_id !== ownerId) throw new BookingError('appointment not found');
  if (appt.status !== 'booked') throw new BookingError('appointment is not active');
  await db.setStatus(id, 'cancelled_by_owner');
}

// A clinic cancels: reception calls the owner back to agree a new time.
export async function cancelByClinic(db: Db, id: string, reason: string): Promise<void> {
  const appt = await db.findAppointment(id);
  if (!appt) throw new BookingError('appointment not found');
  if (appt.status !== 'booked') throw new BookingError('appointment is not active');
  await db.setStatus(id, 'cancelled_by_clinic');
  await db.queueCallBack(id, reason);
}
