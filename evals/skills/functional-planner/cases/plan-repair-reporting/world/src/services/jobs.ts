import { insertJob, updateJob } from '../db/jobs.js';
import type { Job, Property } from '../db/types.js';

// Staff log jobs after a tenant phones or emails. Tenants cannot log jobs themselves yet.
export async function logJob(
  property: Property,
  description: string,
  priority: Job['priority'],
  reportedBy: string,
): Promise<Job> {
  return insertJob({
    propertyId: property.id,
    description,
    priority,
    reportedBy,
    status: 'logged',
    contractorId: null,
    quotePence: null,
  });
}

export function needsLandlordApproval(property: Property, quotePence: number): boolean {
  if (property.managementTier !== 'full_management') return true;
  if (property.repairLimitPence === null) return true;
  return quotePence > property.repairLimitPence;
}

export async function assignContractor(job: Job, property: Property, contractorId: string, quotePence: number) {
  const status = needsLandlordApproval(property, quotePence) ? 'awaiting_approval' : 'assigned';
  await updateJob(job.id, { contractorId, quotePence, status });
  return status;
}
