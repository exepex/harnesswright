import { Router } from 'express';
import { copy } from '../copy.js';

export const tenantRouter = Router();

tenantRouter.get('/home', (_req, res) => {
  res.json({ repairs: copy.tenant.reportRepair });
});

tenantRouter.get('/documents', (_req, res) => {
  res.json({ documents: ['tenancy-agreement.pdf', 'gas-safety-certificate.pdf', 'epc.pdf'] });
});
