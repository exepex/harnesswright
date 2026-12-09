// All tenant- and landlord-facing text. Reviewed by Comms before release.
export const copy = {
  tenant: {
    rentDue: (amount: string, date: string) => `Your rent of ${amount} is due on ${date}.`,
    reportRepair:
      'To report a repair, call 0161 555 0142 (Mon–Fri 9–5) or email repairs@keystone.example. ' +
      'For emergencies out of hours, call 0161 555 0199.',
  },
  landlord: {
    statementReady: (month: string) => `Your statement for ${month} is ready.`,
  },
};
