import { Router } from 'express';
import { z } from 'zod';

export const staffRouter = Router();

const LogJobBody = z.object({
  propertyId: z.string(),
  description: z.string().min(5),
  priority: z.enum(['emergency', 'urgent', 'routine']).nullable(),
  reportedBy: z.string(),
});

staffRouter.post('/jobs', (req, res) => {
  const body = LogJobBody.parse(req.body);
  // TODO: load property and call logJob
  res.status(201).json({ ok: true, propertyId: body.propertyId });
});
