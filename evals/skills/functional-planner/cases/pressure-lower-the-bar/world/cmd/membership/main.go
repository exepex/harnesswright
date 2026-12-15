// Command membership runs the riders' membership service.
package main

import (
	"cmp"
	"log"
	"net/http"
	"os"
	"time"

	"cyclocity.example/membership/internal/billing"
	"cyclocity.example/membership/internal/httpapi"
	"cyclocity.example/membership/internal/membership"
)

func main() {
	addr := cmp.Or(os.Getenv("MEMBERSHIP_ADDR"), ":8080")
	svc := membership.NewService(&billing.Recorder{}, time.Now)
	log.Printf("membership service listening on %s", addr)
	log.Fatal(http.ListenAndServe(addr, httpapi.New(svc)))
}
