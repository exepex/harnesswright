import express from 'express';
import { Db } from './db';
import { appointmentRoutes } from './routes/appointments';

export function createApp(db: Db) {
  const app = express();
  app.use(express.json());
  // Auth middleware (owner and staff tokens) sets res.locals.ownerId; see src/auth.ts in the platform package.
  app.use(appointmentRoutes(db));
  app.get('/health', (_req, res) => res.json({ ok: true }));
  return app;
}
