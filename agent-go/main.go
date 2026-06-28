package main

import (
	"context"
	"flag"
	"os"
	"os/signal"
	"path/filepath"
	"syscall"
	"time"

	"github.com/soc-modular/agent-go/buffer"
	"github.com/soc-modular/agent-go/collector"
	"github.com/soc-modular/agent-go/config"
	"github.com/soc-modular/agent-go/identity"
	"github.com/soc-modular/agent-go/logutil"
	"github.com/soc-modular/agent-go/sender"

	_ "github.com/soc-modular/agent-go/collectors"
)

func main() {
	cfg := config.DefaultConfig()

	flag.BoolVar(&cfg.LogJSON, "json", cfg.LogJSON, "log em formato JSON estruturado")
	flag.BoolVar(&cfg.LogCompact, "compact", cfg.LogCompact, "log compacto (menos verbose)")
	serverURL := flag.String("server", "", "URL do servidor central (Core API)")
	vectorURL := flag.String("vector", "", "URL do Vector para envio de eventos (opcional, fallback para --server)")
	apiKey := flag.String("api-key", "", "API key para autenticacao (opcional — auto-registro se vazio)")
	identityPath := flag.String("identity", "agent-identity.json", "caminho do arquivo de identidade do agente")
	noServer := flag.Bool("local", false, "modo local (sem config remota)")
	batchSize := flag.Int("batch", cfg.BatchSize, "tamanho do batch de eventos")
	help := flag.Bool("help", false, "mostra ajuda")
	flag.Parse()

	if *help {
		flag.PrintDefaults()
		os.Exit(0)
	}

	logutil.JSONLog = cfg.LogJSON
	logutil.Compact = cfg.LogCompact

	logutil.Info("Agente SOC V2.0 iniciando...")

	serverAddr := os.Getenv("CORE_API_URL")
	if *serverURL != "" {
		serverAddr = *serverURL
	}
	if serverAddr == "" {
		serverAddr = "http://localhost:8090"
	}

	vectorAddr := os.Getenv("VECTOR_URL")
	if *vectorURL != "" {
		vectorAddr = *vectorURL
	}
	if vectorAddr == "" {
		vectorAddr = serverAddr
	}

	cfg.ServerURL = serverAddr
	cfg.VectorURL = vectorAddr
	cfg.BatchSize = *batchSize

	ident, err := identity.LoadOrRegister(serverAddr, *identityPath)
	if err != nil {
		logutil.Warnf("Registro no servidor falhou: %v (continuando sem autenticacao)", err)
	}
	if ident != nil {
		if *apiKey == "" {
			cfg.APIKey = ident.AgentKey
		}
		logutil.Infof("Agente ID: %s", ident.AgentID)
		if err := ident.WaitApproval(context.Background(), cfg.ServerURL, 5*time.Minute); err != nil {
			logutil.Warnf("Aguardando aprovacao: %v", err)
		}
	}
	if *apiKey != "" {
		cfg.APIKey = *apiKey
	}

	var collectors []collector.Collector

	if !*noServer && ident != nil {
		serverCfg, err := config.FetchConfig(cfg.ServerURL, cfg.APIKey, 3)
		if err == nil && serverCfg != nil {
			cfg = *serverCfg
			logutil.Infof("Config remota carregada: %d coletores", len(cfg.Collectors))
		} else if err != nil {
			logutil.Infof("Config remota indisponivel: %v (usando config local)", err)
		} else {
			logutil.Info("Nenhuma config remota (404), usando config local")
		}
	}

	logutil.Infof("Plugins disponiveis: %v", collector.ListPlugins())

	if len(cfg.Collectors) == 0 {
		cfg.Collectors = config.DefaultConfig().Collectors
	}

	for _, cc := range cfg.Collectors {
		if !cc.Enabled {
			continue
		}
		plugin, ok := collector.GetPlugin(cc.Type)
		if !ok {
			logutil.Warnf("Collector tipo '%s' nao encontrado (plugin desconhecido)", cc.Type)
			continue
		}
		col, err := plugin.Create(cc.Options)
		if err != nil {
			logutil.Errorf("Erro criando collector '%s': %v", cc.ID, err)
			continue
		}
		collectors = append(collectors, col)
		logutil.Infof("Collector '%s' (%s) registrado", cc.ID, cc.Type)
	}

	if len(collectors) == 0 {
		logutil.Warn("Nenhum collector configurado, usando fake collector")
		fakePlugin, ok := collector.GetPlugin("fake")
		if ok {
			col, _ := fakePlugin.Create(nil)
			collectors = append(collectors, col)
		}
	}

	ctx, cancel := context.WithCancel(context.Background())
	defer cancel()

	buf, err := buffer.NewFileBuffer(filepath.Join(filepath.Dir(*identityPath), "agent-buffer.jsonl"))
	if err != nil {
		logutil.Fatalf("Erro ao criar buffer: %v", err)
	}
	defer buf.Close()
	logutil.Infof("Buffer: %d eventos pendentes", buf.Len())

	eventCh := make(chan collector.Event, 1000)

	for _, col := range collectors {
		if err := col.Start(ctx, eventCh); err != nil {
			logutil.Errorf("Erro ao iniciar collector: %v", err)
		}
	}

	snd := sender.NewSender(cfg.VectorURL, cfg.APIKey, buf, cfg.BatchSize)
	if err := snd.Start(ctx, eventCh); err != nil {
		logutil.Fatalf("Erro ao iniciar sender: %v", err)
	}

	logutil.Info("Agente pronto. Sinais: SIGINT/SIGTERM para encerrar.")

	sigCh := make(chan os.Signal, 1)
	signal.Notify(sigCh, syscall.SIGINT, syscall.SIGTERM, syscall.SIGQUIT)
	<-sigCh

	logutil.Info("Encerrando agente...")
	cancel()

	for _, col := range collectors {
		col.Stop()
	}
	snd.Stop()

	time.Sleep(1 * time.Second)
	logutil.Info("Agente encerrado.")
	os.Exit(0)
}


