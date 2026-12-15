// Package billing sends billing events to the payments service. This service never takes payment itself.
package billing

import "time"

// Kinds of billing event.
const (
	Charge = "charge"
	Refund = "refund"
)

// Event is one message to the payments service.
type Event struct {
	Kind        string    `json:"kind"`
	AccountID   string    `json:"account_id"`
	AmountCents int       `json:"amount_cents"`
	At          time.Time `json:"at"`
}

// Hooks receives billing events.
type Hooks interface{ Send(Event) }

// Recorder keeps events in memory. Tests and local runs use it.
type Recorder struct{ Events []Event }

func (r *Recorder) Send(e Event) { r.Events = append(r.Events, e) }
