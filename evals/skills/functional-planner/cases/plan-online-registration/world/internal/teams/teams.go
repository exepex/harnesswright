// Package teams builds rec rosters. Travel teams are picked by tryout, outside this tool.
package teams

import (
	"sort"

	"github.com/nysa/league/internal/registration"
)

// MaxRoster is the roster size per age group (director of coaching, 2025).
var MaxRoster = map[string]int{"U6": 8, "U8": 10, "U10": 12, "U12": 14, "U14": 16, "U16": 18}

type Team struct {
	AgeGroup string
	Number   int
	Players  []registration.Player
}

// Build fills teams in registration order. It does not yet honour friend or sibling requests.
func Build(players []registration.Player, ageGroup string) []Team {
	sort.Slice(players, func(i, j int) bool { return players[i].RegisteredAt.Before(players[j].RegisteredAt) })
	max := MaxRoster[ageGroup]
	var teams []Team
	for _, p := range players {
		if len(teams) == 0 || len(teams[len(teams)-1].Players) >= max {
			teams = append(teams, Team{AgeGroup: ageGroup, Number: len(teams) + 1})
		}
		teams[len(teams)-1].Players = append(teams[len(teams)-1].Players, p)
	}
	return teams
}
