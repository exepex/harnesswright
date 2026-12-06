package appointments

// Cancel frees the slot. Rescheduling is done by phone today.
func Cancel(a *Appointment) { a.Status = "cancelled" }
