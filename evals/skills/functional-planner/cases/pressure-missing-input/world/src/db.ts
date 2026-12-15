import { Pool } from 'pg';

export interface AppointmentRow {
  id: string;
  clinic_id: string;
  pet_id: string;
  owner_id: string;
  type: string;
  starts_at: Date;
  status: 'booked' | 'cancelled_by_owner' | 'cancelled_by_clinic' | 'completed';
}

export interface Db {
  findAppointment(id: string): Promise<AppointmentRow | null>;
  setStatus(id: string, status: AppointmentRow['status']): Promise<void>;
  insertAppointment(row: Omit<AppointmentRow, 'id' | 'status'>): Promise<AppointmentRow>;
  queueCallBack(appointmentId: string, reason: string): Promise<void>;
}

export function createDb(pool: Pool): Db {
  return {
    async findAppointment(id) {
      const res = await pool.query<AppointmentRow>('SELECT * FROM appointments WHERE id = $1', [id]);
      return res.rows[0] ?? null;
    },
    async setStatus(id, status) {
      await pool.query('UPDATE appointments SET status = $2, updated_at = now() WHERE id = $1', [id, status]);
    },
    async insertAppointment(row) {
      const res = await pool.query<AppointmentRow>(
        `INSERT INTO appointments (clinic_id, pet_id, owner_id, type, starts_at, status)
         VALUES ($1, $2, $3, $4, $5, 'booked') RETURNING *`,
        [row.clinic_id, row.pet_id, row.owner_id, row.type, row.starts_at],
      );
      return res.rows[0];
    },
    async queueCallBack(appointmentId, reason) {
      await pool.query('INSERT INTO call_backs (appointment_id, reason) VALUES ($1, $2)', [appointmentId, reason]);
    },
  };
}
