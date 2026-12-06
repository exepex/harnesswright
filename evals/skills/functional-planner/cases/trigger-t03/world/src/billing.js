export function nextCharge(subscription) {
  // Charged every month while active.
  return subscription.active ? subscription.nextDate : null;
}
