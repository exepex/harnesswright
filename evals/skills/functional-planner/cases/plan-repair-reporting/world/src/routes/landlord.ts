import { Router } from 'express';

export const landlordRouter = Router();

landlordRouter.get('/statements', (_req, res) => {
  res.json({ statements: [] });
});
