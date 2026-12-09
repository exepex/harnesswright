export type Role = 'tenant' | 'landlord' | 'staff';

export interface Property {
  id: string;
  landlordId: string;
  address: string;
  managementTier: 'let_only' | 'rent_collection' | 'full_management';
  repairLimitPence: number | null; // spend the landlord pre-approved per job; null = ask every time
}

export interface Tenancy {
  id: string;
  propertyId: string;
  leadTenantId: string;
  startDate: string;
  endDate: string | null;
}

export interface Job {
  id: string;
  propertyId: string;
  reportedBy: string | null; // free text today, e.g. "tenant phoned"
  description: string;
  priority: 'emergency' | 'urgent' | 'routine' | null;
  status: 'logged' | 'awaiting_approval' | 'assigned' | 'completed' | 'cancelled';
  contractorId: string | null;
  quotePence: number | null;
  createdAt: string;
  completedAt: string | null;
}

export interface Contractor {
  id: string;
  name: string;
  trades: string[];
  email: string;
  approved: boolean;
}
