import { Pool } from 'pg';
import { createApp } from './app';
import { createDb } from './db';

const pool = new Pool({ connectionString: process.env.DATABASE_URL });
const port = Number(process.env.PORT ?? 3000);

createApp(createDb(pool)).listen(port, () => {
  console.log(`booking API listening on ${port}`);
});
