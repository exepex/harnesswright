package registration

import "time"

// Player is one child registered for one season.
type Player struct {
	ID            string
	FirstName     string
	LastName      string
	BirthDate     time.Time
	Gender        string // "F", "M" or "X"; used only for girls-only divisions
	Season        string
	FamilyID      string // set by the registrar: same household = same family
	GuardianName  string
	GuardianEmail string
	Program       string // "rec" or "travel"
	Assistance    bool   // registrar ticks this when the treasurer approves
	RegisteredAt  time.Time
}

// AgeGroup returns the U-group for the season using the national birth-year rule.
func AgeGroup(birth time.Time, seasonYear int) string {
	age := seasonYear - birth.Year()
	switch {
	case age <= 6:
		return "U6"
	case age <= 8:
		return "U8"
	case age <= 10:
		return "U10"
	case age <= 12:
		return "U12"
	case age <= 14:
		return "U14"
	default:
		return "U16"
	}
}
