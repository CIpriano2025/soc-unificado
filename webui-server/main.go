package main

import (
	"embed"
	"flag"
	"fmt"
	"io/fs"
	"log"
	"net/http"
	"os"
	"strings"
)

//go:embed webui/index.html webui/styles.css webui/app.js
var webUI embed.FS

func main() {
	port := flag.String("port", "8080", "porta do servidor web")
	apiURL := flag.String("api", os.Getenv("SOC_API_URL"), "URL base da Core API (ex: http://soc-server:8090)")
	key := flag.String("key", os.Getenv("SOC_API_KEY"), "chave de API para autenticacao")
	flag.Parse()

	if *apiURL == "" {
		*apiURL = "http://localhost:8090"
	}
	if *key == "" {
		*key = os.Getenv("API_KEY")
	}

	webRoot, err := fs.Sub(webUI, "webui")
	if err != nil {
		log.Fatalf("Erro ao carregar webui: %v", err)
	}

	mux := http.NewServeMux()
	mux.Handle("/", injectConfig(webRoot, *apiURL, *key))

	addr := ":" + *port
	log.Printf("Web UI standalone — servindo em http://localhost%s", addr)
	log.Printf("  API: %s", *apiURL)
	if err := http.ListenAndServe(addr, mux); err != nil {
		log.Fatalf("Erro ao iniciar: %v", err)
	}
}

func injectConfig(root fs.FS, apiURL, apiKey string) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		if r.URL.Path == "index.html" || r.URL.Path == "/index.html" || r.URL.Path == "" || r.URL.Path == "/" {
			data, err := fs.ReadFile(root, "index.html")
			if err != nil {
				http.Error(w, "not found", http.StatusNotFound)
				return
			}
			html := string(data)
			html = strings.ReplaceAll(html, "</head>",
				fmt.Sprintf("<script>window.__API_URL__='%s';window.__API_KEY__='%s';</script></head>",
					strings.TrimRight(apiURL, "/"), apiKey))
			w.Header().Set("Content-Type", "text/html; charset=utf-8")
			w.Write([]byte(html))
			return
		}
		http.FileServer(http.FS(root)).ServeHTTP(w, r)
	})
}
