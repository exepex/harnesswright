import { NextFunction, Request, Response, Router } from 'express';
import { Db } from '../db';
import { book, cancelByOwner, cancelByClinic, BookingError } from '../appointments';

export function appointmentRoutes(db: Db): Router {
  const r = Router();

  r.post('/appointments', async (req, res, next) => {
    try {
      const { clinicId, petId, type, startsAt } = req.body;
      const appt = await book(db, { clinicId, petId, ownerId: res.locals.ownerId, type, startsAt: new Date(startsAt) });
      res.status(201).json(appt);
    } catch (err) {
      next(err);
    }
  });

  r.post('/appointments/:id/cancel', async (req, res, next) => {
    try {
      await cancelByOwner(db, req.params.id, res.locals.ownerId);
      res.status(204).end();
    } catch (err) {
      next(err);
    }
  });

  // Staff only: the clinic portal calls this with a staff token.
  r.post('/clinic/appointments/:id/cancel', async (req, res, next) => {
    try {
      await cancelByClinic(db, req.params.id, String(req.body.reason ?? 'not given'));
      res.status(204).end();
    } catch (err) {
      next(err);
    }
  });

  r.use((err: unknown, _req: Request, res: Response, next: NextFunction) => {
    if (err instanceof BookingError) return res.status(400).json({ error: err.message });
    next(err);
  });

  return r;
}
