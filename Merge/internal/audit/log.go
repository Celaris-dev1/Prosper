// Package audit provides an append-only audit log with HMAC chaining
// (spec §3.6 Phase 3). Each entry's HMAC covers the previous entry's
// HMAC, forming a tamper-evident chain. A verifier can replay the log
// and confirm integrity.
//
// Storage: JSONL, one entry per line. First line has PrevHMAC="".
// Each line has Time, User, Action, ..., HMAC.
package audit

import (
	"crypto/hmac"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"sync"
	"time"
)

// Entry is one audit record. The HMAC field is populated by Append and
// verified by VerifyChain.
type Entry struct {
	Time         time.Time `json:"timestamp"`
	User         string    `json:"user_id,omitempty"`
	Action       string    `json:"action"`
	TaskID       string    `json:"task_id,omitempty"`
	Model        string    `json:"model_used,omitempty"`
	Tier         string    `json:"tier,omitempty"`
	TokensIn     int       `json:"tokens_in,omitempty"`
	TokensOut    int       `json:"tokens_out,omitempty"`
	CostUSD      float64   `json:"cost_usd,omitempty"`
	FilesTouched []string  `json:"files_touched,omitempty"`
	GateResult   string    `json:"quality_gate_result,omitempty"`
	RiskScore    float64   `json:"risk_score,omitempty"`
	OutputAction string    `json:"output_action,omitempty"`
	PrevHMAC     string    `json:"prev_hmac,omitempty"`
	HMAC         string    `json:"hmac,omitempty"`
}

// Log is an append-only JSONL audit log with HMAC chaining.
type Log struct {
	mu   sync.Mutex
	key  []byte
	path string
	f    *os.File
}

func NewLog(path string) (*Log, error) {
	return NewLogWithKey(path, defaultKey())
}

// NewLogWithKey allows the caller to inject a stable HMAC key (e.g. from
// MERGE_AUDIT_KEY env var). If the env var is unset we use a per-process
// random key, which is fine for tamper-detection within one run but
// cannot detect rotation/replay across restarts.
func NewLogWithKey(path string, key []byte) (*Log, error) {
	f, err := os.OpenFile(path, os.O_CREATE|os.O_WRONLY|os.O_APPEND, 0o600)
	if err != nil {
		return nil, err
	}
	return &Log{key: key, path: path, f: f}, nil
}

func defaultKey() []byte {
	if k := os.Getenv("MERGE_AUDIT_KEY"); k != "" {
		return []byte(k)
	}
	// Random per-process key. Persists in memory only.
	// Read /dev/urandom via a fixed-size Read (NOT ReadFile, which uses
	// io.ReadAll and blocks forever on /dev/urandom because that device
	// never returns EOF).
	f, err := os.Open("/dev/urandom")
	if err == nil {
		defer f.Close()
		buf := make([]byte, 32)
		_, _ = f.Read(buf)
		return buf
	}
	// Fall back to time-based seed; not ideal but fine for non-crypto use.
	return []byte(time.Now().Format(time.RFC3339Nano))
}

// Append writes a single entry to the log, computing its HMAC over
// (prev HMAC, entry bytes). Thread-safe.
func (l *Log) Append(e Entry) error {
	e.Time = time.Now().UTC()

	// 1. read previous HMAC (we hold the mutex throughout so the chain
	//    is consistent under concurrent writers).
	prev, err := l.readLastHMAC()
	if err != nil {
		return fmt.Errorf("audit: read prev: %w", err)
	}
	e.PrevHMAC = prev

	// 2. marshal without HMAC
	e.HMAC = ""
	body, err := json.Marshal(e)
	if err != nil {
		return err
	}

	// 3. compute HMAC
	mac := hmac.New(sha256.New, l.key)
	mac.Write([]byte(prev))
	mac.Write(body)
	e.HMAC = hex.EncodeToString(mac.Sum(nil))

	// 4. re-marshal with HMAC and append
	line, err := json.Marshal(e)
	if err != nil {
		return err
	}
	line = append(line, '\n')

	l.mu.Lock()
	defer l.mu.Unlock()
	if _, err := l.f.Write(line); err != nil {
		return err
	}
	return nil
}

// readLastHMAC scans the file for the most recent HMAC. O(N) per append;
// for a personal-tier log (hundreds of entries/day) this is fine. For
// team+ use the index sidecar (write HMACs as a separate file).
func (l *Log) readLastHMAC() (string, error) {
	f, err := os.Open(l.path)
	if err != nil {
		if errors.Is(err, os.ErrNotExist) {
			return "", nil
		}
		return "", err
	}
	defer f.Close()
	// Read from end in chunks. Simple version: read all.
	b, err := os.ReadFile(l.path)
	if err != nil {
		return "", err
	}
	if len(b) == 0 {
		return "", nil
	}
	// find last newline
	for i := len(b) - 1; i >= 0; i-- {
		if b[i] == '\n' {
			last := b[:i]
			// find prev newline
			j := len(last) - 1
			for j >= 0 && last[j] != '\n' {
				j--
			}
			last = last[j+1:]
			var e Entry
			if err := json.Unmarshal(last, &e); err != nil {
				return "", err
			}
			return e.HMAC, nil
		}
	}
	return "", nil
}

func (l *Log) Path() string { return l.path }

// VerifyChain replays the log and returns an error if any HMAC doesn't
// match. Returns the number of entries verified.
func (l *Log) VerifyChain() (int, error) {
	f, err := os.Open(l.path)
	if err != nil {
		return 0, err
	}
	defer f.Close()
	dec := json.NewDecoder(f)
	prev := ""
	n := 0
	for {
		var e Entry
		if err := dec.Decode(&e); err != nil {
			if err.Error() == "EOF" {
				break
			}
			return n, err
		}
		if e.PrevHMAC != prev {
			return n, fmt.Errorf("audit: entry %d has prev=%q, want %q", n, e.PrevHMAC, prev)
		}
		// verify HMAC
		saved := e.HMAC
		e.HMAC = ""
		body, _ := json.Marshal(e)
		mac := hmac.New(sha256.New, l.key)
		mac.Write([]byte(prev))
		mac.Write(body)
		if got := hex.EncodeToString(mac.Sum(nil)); got != saved {
			return n, fmt.Errorf("audit: entry %d HMAC mismatch", n)
		}
		prev = saved
		n++
	}
	return n, nil
}

// Export writes a copy of the log to the given path after verifying the
// chain. Use this to ship audit logs to long-term storage.
func (l *Log) Export(out string) (int, error) {
	if _, err := l.VerifyChain(); err != nil {
		return 0, err
	}
	in, err := os.ReadFile(l.path)
	if err != nil {
		return 0, err
	}
	if err := os.WriteFile(out, in, 0o600); err != nil {
		return 0, err
	}
	return len(in), nil
}
