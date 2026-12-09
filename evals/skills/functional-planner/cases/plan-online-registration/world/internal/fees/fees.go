// Package fees holds the fee schedule. Amounts are set each year by the board; see docs/board/.
package fees

import "github.com/nysa/league/internal/registration"

const (
	RecFeeCents     int64 = 14500 // per season, 2026 schedule
	TravelFeeCents  int64 = 32000
	SiblingDiscount       = 0.20  // off each additional child after the first
	FamilyCapCents  int64 = 40000 // rec only
	LateFeeCents    int64 = 2500
)

// PlayerFee is the base fee before discounts.
func PlayerFee(p registration.Player) int64 {
	if p.Program == "travel" {
		return TravelFeeCents
	}
	return RecFeeCents
}

// FamilyTotal applies the sibling discount and the rec family cap.
// Assistance players are charged zero here; the treasurer handles partial assistance by hand.
func FamilyTotal(players []registration.Player, season string) int64 {
	var total, rec int64
	paying := 0
	for _, p := range players {
		if p.Assistance {
			continue
		}
		fee := PlayerFee(p)
		if paying > 0 {
			fee = fee - int64(float64(fee)*SiblingDiscount)
		}
		paying++
		if p.Program == "rec" {
			rec += fee
		} else {
			total += fee
		}
	}
	if rec > FamilyCapCents {
		rec = FamilyCapCents
	}
	return total + rec
}
