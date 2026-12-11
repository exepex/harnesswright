package httpapi

import (
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
	"time"

	"cyclocity.example/membership/internal/billing"
	"cyclocity.example/membership/internal/membership"
)

func TestJoinGetAndCancel(t *testing.T) {
	h := New(membership.NewService(&billing.Recorder{}, time.Now))
	cases := []struct {
		method, path, body string
		want               int
	}{
		{"POST", "/v1/members", `{"id":"r1","email":"r1@example.org","plan":"annual"}`, http.StatusCreated},
		{"POST", "/v1/members", `{"id":"r1","email":"r1@example.org","plan":"annual"}`, http.StatusConflict},
		{"POST", "/v1/members", `{"id":"r2","plan":"weekly"}`, http.StatusBadRequest},
		{"GET", "/v1/members/r1", "", http.StatusOK},
		{"GET", "/v1/members/nobody", "", http.StatusNotFound},
		{"POST", "/v1/members/r1/cancel", "", http.StatusOK},
		{"POST", "/v1/members/r1/cancel", "", http.StatusConflict},
	}
	for _, c := range cases {
		rec := httptest.NewRecorder()
		h.ServeHTTP(rec, httptest.NewRequest(c.method, c.path, strings.NewReader(c.body)))
		if rec.Code != c.want {
			t.Errorf("%s %s: status %d, want %d (%s)", c.method, c.path, rec.Code, c.want, rec.Body)
		}
	}
}
