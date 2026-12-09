import knex from 'knex';
import type { Job } from './types.js';

const db = knex({ client: 'pg', connection: process.env.DATABASE_URL });

export async function insertJob(job: Omit<Job, 'id' | 'createdAt' | 'completedAt'>): Promise<Job> {
  const [row] = await db('jobs').insert(job).returning('*');
  return row;
}

export async function jobsForProperty(propertyId: string): Promise<Job[]> {
  return db('jobs').where({ propertyId }).orderBy('createdAt', 'desc');
}

export async function updateJob(id: string, patch: Partial<Job>): Promise<void> {
  await db('jobs').where({ id }).update(patch);
}
