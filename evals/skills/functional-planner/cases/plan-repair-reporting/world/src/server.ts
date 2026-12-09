import express from 'express';
import { tenantRouter } from './routes/tenant.js';
import { landlordRouter } from './routes/landlord.js';
import { staffRouter } from './routes/staff.js';

const app = express();
app.use(express.json());
app.use('/tenant', tenantRouter);
app.use('/landlord', landlordRouter);
app.use('/staff', staffRouter);

app.listen(3000, () => console.log('Keystone Portal on :3000'));
