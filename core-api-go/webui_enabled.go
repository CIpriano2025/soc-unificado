//go:build webui

package main

import (
	"embed"
	"io/fs"
	"net/http"
	"os"
	"strings"
)

//go:embed webui/index.html webui/styles.css webui/app.js
var webUI embed.FS

func registerWebUI(mux *http.ServeMux) {
	webRoot, _ := fs.Sub(webUI, "webui")
	mux.Handle("/ui/", http.StripPrefix("/ui/", injectAPIKey(webRoot)))
	mux.HandleFunc("/", func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "/" {
			http.Redirect(w, r, "/ui/", http.StatusFound)
			return
		}
		http.NotFound(w, r)
	})
}

func injectAPIKey(root fs.FS) http.Handler {
	apiKey := os.Getenv("SOC_API_KEY")
	if apiKey == "" {
		apiKey = os.Getenv("API_KEY")
	}
	apiURL := os.Getenv("SOC_API_URL")
	if apiURL == "" {
		apiURL = "http://localhost:8090"
	}
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "index.html" || r.URL.Path == "/index.html" || r.URL.Path == "" || r.URL.Path == "/" {
			data, err := fs.ReadFile(root, "index.html")
			if err != nil {
				http.Error(w, "not found", http.StatusNotFound)
				return
			}
			html := string(data)
			html = strings.ReplaceAll(html, "</head>", "<script>window.__API_URL__='"+strings.TrimRight(apiURL, "/")+"';window.__API_KEY__='"+apiKey+"';</script></head>")
			w.Header().Set("Content-Type", "text/html; charset=utf-8")
			w.Write([]byte(html))
			return
		}
		http.FileServer(http.FS(root)).ServeHTTP(w, r)
	})
}
