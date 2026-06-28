//go:build !webui

package main

import "net/http"

func registerWebUI(mux *http.ServeMux) {
	// no web UI — API-only mode
}
