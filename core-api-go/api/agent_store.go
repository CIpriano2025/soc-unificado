package api

import (
	"crypto/rand"
	"encoding/hex"
	"encoding/json"
	"os"
	"sync"
	"time"
)

type Agent struct {
	ID        string `json:"agent_id"`
	Key       string `json:"agent_key"`
	Hostname  string `json:"hostname"`
	IP        string `json:"ip"`
	Status    string `json:"status"`
	CreatedAt string `json:"created_at"`
	LastSeen  string `json:"last_seen,omitempty"`
	Version   string `json:"version,omitempty"`
}

type AgentStore struct {
	mu      sync.RWMutex
	agents  map[string]*Agent
	dbPath  string
}

func NewAgentStore(dbPath string) *AgentStore {
	s := &AgentStore{
		agents: make(map[string]*Agent),
		dbPath: dbPath,
	}
	s.load()
	if len(s.agents) == 0 {
		s.seed()
	}
	return s
}

func (s *AgentStore) load() {
	if s.dbPath == "" {
		return
	}
	data, err := os.ReadFile(s.dbPath)
	if err != nil {
		return
	}
	var agents []*Agent
	if err := json.Unmarshal(data, &agents); err != nil {
		return
	}
	for _, a := range agents {
		s.agents[a.ID] = a
	}
}

func (s *AgentStore) save() {
	if s.dbPath == "" {
		return
	}
	agents := make([]*Agent, 0, len(s.agents))
	for _, a := range s.agents {
		agents = append(agents, a)
	}
	data, err := json.Marshal(agents)
	if err != nil {
		return
	}
	os.WriteFile(s.dbPath, data, 0644)
}

func (s *AgentStore) seed() {
	key := generateKey()
	a := &Agent{
		ID:        "soc-admin",
		Key:       key,
		Hostname:  "soc-server",
		IP:        "127.0.0.1",
		Status:    "approved",
		CreatedAt: time.Now().UTC().Format(time.RFC3339),
	}
	s.agents[a.ID] = a
	s.save()
}

func (s *AgentStore) Register(hostname, ip, version string) *Agent {
	s.mu.Lock()
	defer s.mu.Unlock()
	for _, a := range s.agents {
		if a.Hostname == hostname && a.Status == "approved" {
			a.LastSeen = time.Now().UTC().Format(time.RFC3339)
			s.save()
			return a
		}
	}
	a := &Agent{
		ID:        generateID(),
		Key:       generateKey(),
		Hostname:  hostname,
		IP:        ip,
		Status:    "pending",
		CreatedAt: time.Now().UTC().Format(time.RFC3339),
		Version:   version,
	}
	s.agents[a.ID] = a
	s.save()
	return a
}

func (s *AgentStore) Approve(id string) bool {
	s.mu.Lock()
	defer s.mu.Unlock()
	a, ok := s.agents[id]
	if !ok {
		return false
	}
	a.Status = "approved"
	s.save()
	return true
}

func (s *AgentStore) Block(id string) bool {
	s.mu.Lock()
	defer s.mu.Unlock()
	a, ok := s.agents[id]
	if !ok {
		return false
	}
	a.Status = "blocked"
	s.save()
	return true
}

func (s *AgentStore) Delete(id string) bool {
	s.mu.Lock()
	defer s.mu.Unlock()
	if _, ok := s.agents[id]; !ok {
		return false
	}
	delete(s.agents, id)
	s.save()
	return true
}

func (s *AgentStore) Validate(key string) (*Agent, bool) {
	s.mu.RLock()
	defer s.mu.RUnlock()
	for _, a := range s.agents {
		if a.Key == key && a.Status == "approved" {
			return a, true
		}
	}
	return nil, false
}

func (s *AgentStore) List(status string) []*Agent {
	s.mu.RLock()
	defer s.mu.RUnlock()
	result := make([]*Agent, 0, len(s.agents))
	for _, a := range s.agents {
		if status == "" || a.Status == status {
			result = append(result, a)
		}
	}
	return result
}

func (s *AgentStore) UpdateLastSeen(id string) {
	s.mu.Lock()
	defer s.mu.Unlock()
	if a, ok := s.agents[id]; ok {
		a.LastSeen = time.Now().UTC().Format(time.RFC3339)
		s.save()
	}
}

func generateID() string {
	b := make([]byte, 8)
	rand.Read(b)
	return "agt-" + hex.EncodeToString(b)
}

func generateKey() string {
	b := make([]byte, 24)
	rand.Read(b)
	return "soc-key-" + hex.EncodeToString(b)
}
