package main

import (
	"flag"
	"fmt"
	"log"
	"os"

	"github.com/nysa/league/internal/fees"
	"github.com/nysa/league/internal/registration"
)

func main() {
	importPath := flag.String("import", "", "registrations CSV exported from the registrar's spreadsheet")
	season := flag.String("season", "2027-spring", "season ID")
	flag.Parse()

	if *importPath == "" {
		flag.Usage()
		os.Exit(2)
	}
	f, err := os.Open(*importPath)
	if err != nil {
		log.Fatal(err)
	}
	defer f.Close()

	players, err := registration.ImportCSV(f, *season)
	if err != nil {
		log.Fatal(err)
	}
	families := registration.GroupByFamily(players)
	var total int64
	for _, fam := range families {
		total += fees.FamilyTotal(fam, *season)
	}
	fmt.Printf("imported %d players in %d families, fees due $%.2f\n", len(players), len(families), float64(total)/100)
}
