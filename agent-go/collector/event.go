package collector

import "time"

type FileEvt struct {
	Path     string `json:"path,omitempty"`
	Name     string `json:"name,omitempty"`
	Hash     string `json:"hash,omitempty"`
	Size     int64  `json:"size,omitempty"`
	Modified string `json:"modified,omitempty"`
}

type RegistryEvt struct {
	KeyPath  string `json:"key_path,omitempty"`
	Value    string `json:"value,omitempty"`
	OldValue string `json:"old_value,omitempty"`
}

type Event struct {
	Timestamp string      `json:"@timestamp"`
	IP        string      `json:"ip"`
	Hostname  string      `json:"hostname"`
	User      string      `json:"user"`
	Exe       string      `json:"exe"`
	Direction string      `json:"direction"`
	Msg       string      `json:"msg"`
	RecordID  uint64      `json:"record_id,omitempty"`
	Tags      []string    `json:"tags,omitempty"`
	EventCode string      `json:"event_code,omitempty"`
	File      FileEvt     `json:"file,omitempty"`
	Registry  RegistryEvt `json:"registry,omitempty"`
}

func NewEvent(ip, hostname, user, exe, direction, msg string) Event {
	return Event{
		Timestamp: time.Now().UTC().Format(time.RFC3339),
		IP:        ip,
		Hostname:  hostname,
		User:      user,
		Exe:       exe,
		Direction: direction,
		Msg:       msg,
	}
}
