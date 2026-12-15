package membership

import (
	"testing"
	"time"

	"cyclocity.example/membership/internal/billing"
)

func joinAnnualOn(t *testing.T, now *time.Time) (*Service, *billing.Recorder) {
	rec := &billing.Recorder{}
	s := NewService(rec, func() time.Time { return *now })
	if _, err := s.Join("r1", "r1@example.org", Annual, ""); err != nil {
		t.Fatal(err)
	}
	return s, rec
}

func TestBillingDayIsCappedAt28(t *testing.T) {
	for joined, want := range map[string]int{"2026-03-05": 5, "2026-03-28": 28, "2026-03-31": 28} {
		d, _ := time.Parse("2006-01-02", joined)
		if got := BillingDay(d); got != want {
			t.Errorf("BillingDay(%s) = %d, want %d", joined, got, want)
		}
	}
}

func TestCancelAnnualInCoolingOffRefundsInFull(t *testing.T) {
	now := time.Date(2026, 4, 1, 9, 0, 0, 0, time.UTC)
	s, rec := joinAnnualOn(t, &now)
	now = now.Add(10 * 24 * time.Hour)
	a, err := s.Cancel("r1")
	if err != nil {
		t.Fatal(err)
	}
	if len(rec.Events) != 2 || rec.Events[1].Kind != billing.Refund || rec.Events[1].AmountCents != 9600 {
		t.Fatalf("events = %+v, want a charge then a full refund", rec.Events)
	}
	if a.CanRide(now.Add(time.Hour)) {
		t.Error("a refunded member can still ride")
	}
}

func TestCancelAnnualAfterCoolingOffRunsToRenewal(t *testing.T) {
	now := time.Date(2026, 4, 1, 9, 0, 0, 0, time.UTC)
	s, rec := joinAnnualOn(t, &now)
	now = time.Date(2026, 11, 20, 9, 0, 0, 0, time.UTC)
	a, err := s.Cancel("r1")
	if err != nil {
		t.Fatal(err)
	}
	if want := time.Date(2027, 4, 1, 0, 0, 0, 0, time.UTC); !a.EndsAt.Equal(want) {
		t.Errorf("EndsAt = %v, want %v", a.EndsAt, want)
	}
	if len(rec.Events) != 1 || !a.CanRide(now) {
		t.Errorf("events = %+v, want no refund and riding until the paid term ends", rec.Events)
	}
}
