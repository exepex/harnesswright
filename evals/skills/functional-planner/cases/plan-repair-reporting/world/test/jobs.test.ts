import { describe, expect, it } from 'vitest';
import { needsLandlordApproval } from '../src/services/jobs.js';
import type { Property } from '../src/db/types.js';

const base: Property = {
  id: 'p1',
  landlordId: 'l1',
  address: '4 Elm Row',
  managementTier: 'full_management',
  repairLimitPence: 25000,
};

describe('needsLandlordApproval', () => {
  it('is false under the limit for fully managed', () => {
    expect(needsLandlordApproval(base, 20000)).toBe(false);
  });
  it('is true over the limit', () => {
    expect(needsLandlordApproval(base, 30000)).toBe(true);
  });
  it('is always true for rent collection only', () => {
    expect(needsLandlordApproval({ ...base, managementTier: 'rent_collection' }, 100)).toBe(true);
  });
});
