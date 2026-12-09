package fees

import (
	"testing"

	"github.com/nysa/league/internal/registration"
)

func TestFamilyTotal(t *testing.T) {
	rec := registration.Player{Program: "rec"}
	tests := []struct {
		name    string
		players []registration.Player
		want    int64
	}{
		{"one rec", []registration.Player{rec}, 14500},
		{"two rec", []registration.Player{rec, rec}, 14500 + 11600},
		{"four rec capped", []registration.Player{rec, rec, rec, rec}, 40000},
		{"assistance free", []registration.Player{{Program: "rec", Assistance: true}}, 0},
	}
	for _, tt := range tests {
		if got := FamilyTotal(tt.players, "2027-spring"); got != tt.want {
			t.Errorf("%s: got %d want %d", tt.name, got, tt.want)
		}
	}
}
