package registration

import (
	"encoding/csv"
	"fmt"
	"io"
	"time"
)

// ImportCSV reads the registrar's spreadsheet export.
// Columns: id,first,last,birth_date,gender,family_id,guardian_name,guardian_email,program,assistance,registered_at
func ImportCSV(r io.Reader, season string) ([]Player, error) {
	rows, err := csv.NewReader(r).ReadAll()
	if err != nil {
		return nil, err
	}
	var out []Player
	for i, row := range rows {
		if i == 0 {
			continue
		}
		if len(row) < 11 {
			return nil, fmt.Errorf("row %d: want 11 columns, got %d", i+1, len(row))
		}
		birth, err := time.Parse("2006-01-02", row[3])
		if err != nil {
			return nil, fmt.Errorf("row %d: birth date: %w", i+1, err)
		}
		reg, _ := time.Parse("2006-01-02", row[10])
		out = append(out, Player{
			ID: row[0], FirstName: row[1], LastName: row[2], BirthDate: birth, Gender: row[4],
			FamilyID: row[5], GuardianName: row[6], GuardianEmail: row[7], Program: row[8],
			Assistance: row[9] == "yes", RegisteredAt: reg, Season: season,
		})
	}
	return out, nil
}

// GroupByFamily groups players by FamilyID.
func GroupByFamily(players []Player) map[string][]Player {
	fams := map[string][]Player{}
	for _, p := range players {
		fams[p.FamilyID] = append(fams[p.FamilyID], p)
	}
	return fams
}
