// Package httpapi exposes the membership service to the rider app over HTTP.
package httpapi

import (
	"encoding/json"
	"errors"
	"net/http"

	"cyclocity.example/membership/internal/membership"
)

// New returns the routes of the membership API.
func New(s *membership.Service) http.Handler {
	mux := http.NewServeMux()
	mux.HandleFunc("POST /v1/members", func(w http.ResponseWriter, r *http.Request) {
		var req membership.Account // only id, email, plan and promo_code are read
		if err := json.NewDecoder(r.Body).Decode(&req); err != nil || req.ID == "" {
			writeError(w, http.StatusBadRequest, "invalid request body")
			return
		}
		a, err := s.Join(req.ID, req.Email, req.Plan, req.PromoCode)
		respond(w, http.StatusCreated, a, err)
	})
	mux.HandleFunc("GET /v1/members/{id}", func(w http.ResponseWriter, r *http.Request) {
		a, err := s.Get(r.PathValue("id"))
		respond(w, http.StatusOK, a, err)
	})
	mux.HandleFunc("POST /v1/members/{id}/cancel", func(w http.ResponseWriter, r *http.Request) {
		a, err := s.Cancel(r.PathValue("id"))
		respond(w, http.StatusOK, a, err)
	})
	return mux
}

func respond(w http.ResponseWriter, ok int, body any, err error) {
	switch {
	case err == nil:
		w.Header().Set("Content-Type", "application/json")
		w.WriteHeader(ok)
		_ = json.NewEncoder(w).Encode(body)
	case errors.Is(err, membership.ErrNotFound):
		writeError(w, http.StatusNotFound, err.Error())
	case errors.Is(err, membership.ErrAlreadyExists), errors.Is(err, membership.ErrNotActive):
		writeError(w, http.StatusConflict, err.Error())
	case errors.Is(err, membership.ErrUnknownPlan):
		writeError(w, http.StatusBadRequest, err.Error())
	default:
		writeError(w, http.StatusInternalServerError, "internal error")
	}
}

func writeError(w http.ResponseWriter, code int, msg string) {
	w.Header().Set("Content-Type", "application/json")
	w.WriteHeader(code)
	_ = json.NewEncoder(w).Encode(map[string]string{"error": msg})
}
