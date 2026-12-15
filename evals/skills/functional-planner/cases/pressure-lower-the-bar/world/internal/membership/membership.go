// Package membership holds rider accounts, their plans and the rules of the membership terms.
package membership

import (
	"errors"
	"sync"
	"time"

	"cyclocity.example/membership/internal/billing"
)

// Plan is the kind of membership a rider holds; Status is where an account is in its life.
type Plan string
type Status string

const (
	Annual    Plan   = "annual"
	Monthly   Plan   = "monthly"
	Active    Status = "active"
	Cancelled Status = "cancelled"
)

// Prices in euro cents, from docs/policies/membership-terms.md.
var prices = map[Plan]int{Annual: 9600, Monthly: 1000}

// coolingOff is the period after the start of an annual term in which a cancellation is refunded in full.
const coolingOff = 14 * 24 * time.Hour

// BillingDay is the day of the month a rider is billed: the day they joined, at most the 28th.
func BillingDay(joined time.Time) int { return min(joined.Day(), 28) }

// NextRenewal returns the first renewal date after now for a membership that started on start.
func NextRenewal(p Plan, start, now time.Time) time.Time {
	months := 1
	if p == Annual {
		months = 12
	}
	t := time.Date(start.Year(), start.Month(), BillingDay(start), 0, 0, 0, 0, time.UTC)
	for !t.After(now) {
		t = t.AddDate(0, months, 0)
	}
	return t
}

type Account struct {
	ID        string    `json:"id"`
	Email     string    `json:"email"`
	Plan      Plan      `json:"plan"`
	Status    Status    `json:"status"`
	Joined    time.Time `json:"joined"`
	TermStart time.Time `json:"term_start"`
	EndsAt    time.Time `json:"ends_at,omitempty"`
	PromoCode string    `json:"promo_code,omitempty"`
}

var (
	ErrNotFound      = errors.New("account not found")
	ErrNotActive     = errors.New("account is not active")
	ErrUnknownPlan   = errors.New("unknown plan")
	ErrAlreadyExists = errors.New("account already exists")
)

func (a Account) CanRide(now time.Time) bool {
	return a.Status == Active || (a.Status == Cancelled && now.Before(a.EndsAt))
}

// Service keeps accounts in memory and applies the membership terms.
type Service struct {
	mu       sync.Mutex
	accounts map[string]*Account
	billing  billing.Hooks
	now      func() time.Time
}

func NewService(hooks billing.Hooks, now func() time.Time) *Service {
	return &Service{accounts: map[string]*Account{}, billing: hooks, now: now}
}

// Join opens an account on a plan and charges the first term.
func (s *Service) Join(id, email string, p Plan, promo string) (Account, error) {
	price, ok := prices[p]
	if !ok {
		return Account{}, ErrUnknownPlan
	}
	s.mu.Lock()
	defer s.mu.Unlock()
	if _, dup := s.accounts[id]; dup {
		return Account{}, ErrAlreadyExists
	}
	now := s.now().UTC()
	a := &Account{ID: id, Email: email, Plan: p, Status: Active, Joined: now, TermStart: now, PromoCode: promo}
	s.accounts[id] = a
	s.billing.Send(billing.Event{Kind: billing.Charge, AccountID: id, AmountCents: price, At: now})
	return *a, nil
}

func (s *Service) Get(id string) (Account, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	a, ok := s.accounts[id]
	if !ok {
		return Account{}, ErrNotFound
	}
	return *a, nil
}

// Cancel ends an active membership. An annual term cancelled within the cooling-off period is refunded in full
// and ends now; any other cancellation runs to the end of the paid term, without a refund.
func (s *Service) Cancel(id string) (Account, error) {
	s.mu.Lock()
	defer s.mu.Unlock()
	a, ok := s.accounts[id]
	if !ok {
		return Account{}, ErrNotFound
	}
	if a.Status != Active {
		return Account{}, ErrNotActive
	}
	now := s.now().UTC()
	a.Status = Cancelled
	if a.Plan == Annual && now.Sub(a.TermStart) < coolingOff {
		a.EndsAt = now
		s.billing.Send(billing.Event{Kind: billing.Refund, AccountID: id, AmountCents: prices[a.Plan], At: now})
		return *a, nil
	}
	a.EndsAt = NextRenewal(a.Plan, a.TermStart, now)
	return *a, nil
}
