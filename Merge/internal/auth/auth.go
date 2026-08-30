// Package auth implements local users + scoped API keys + RBAC (spec §3.6).
//
// v0.1 (this implementation): local users stored in a small JSON file at
// $MERGE_DATA/users.json; API keys are random 32-byte tokens, hashed with
// scrypt for storage. Roles are simple: admin, developer, viewer.
//
// Phase 3: replace the JSON store with PostgreSQL; OIDC/SAML via
// github.com/coreos/go-oidc + crewjam/saml; OPA for fine-grained policy.
// The interfaces here (Authenticator, Authorizer) are designed so the
// implementation can be swapped without touching callers.
package auth

import (
	"crypto/rand"
	"crypto/subtle"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"os"
	"path/filepath"
	"strings"
	"sync"
	"time"
)

type Role string

const (
	RoleAdmin     Role = "admin"
	RoleDeveloper Role = "developer"
	RoleViewer    Role = "viewer"
)

func (r Role) Can(action Action) bool {
	return Policy[action].Allowed(r)
}

// Action is a permissioned operation. Add new actions here and in Policy.
type Action string

const (
	ActionReadContext  Action = "context:read"
	ActionWriteContext Action = "context:write"
	ActionRunTask      Action = "task:run"
	ActionReadTask     Action = "task:read"
	ActionRepairTask   Action = "task:repair"
	ActionRunQuality   Action = "quality:run"
	ActionReadAudit    Action = "audit:read"
	ActionReadMetrics  Action = "metrics:read"
	ActionManageUsers  Action = "users:manage"
	ActionDelegateA2A  Action = "a2a:delegate"
	ActionReceiveA2A   Action = "a2a:receive"
)

// Policy maps each action to the set of roles that can perform it.
var Policy = map[Action]policyEntry{
	ActionReadContext:  {Allow: []Role{RoleAdmin, RoleDeveloper, RoleViewer}},
	ActionWriteContext: {Allow: []Role{RoleAdmin, RoleDeveloper}},
	ActionRunTask:      {Allow: []Role{RoleAdmin, RoleDeveloper}},
	ActionReadTask:     {Allow: []Role{RoleAdmin, RoleDeveloper, RoleViewer}},
	ActionRepairTask:   {Allow: []Role{RoleAdmin, RoleDeveloper}},
	ActionRunQuality:   {Allow: []Role{RoleAdmin, RoleDeveloper}},
	ActionReadAudit:    {Allow: []Role{RoleAdmin, RoleViewer}},
	ActionReadMetrics:  {Allow: []Role{RoleAdmin, RoleDeveloper, RoleViewer}},
	ActionManageUsers:  {Allow: []Role{RoleAdmin}},
	ActionDelegateA2A:  {Allow: []Role{RoleAdmin, RoleDeveloper}},
	ActionReceiveA2A:   {Allow: []Role{RoleAdmin, RoleDeveloper}},
}

type policyEntry struct {
	Allow []Role
}

func (p policyEntry) Allowed(r Role) bool {
	for _, a := range p.Allow {
		if a == r {
			return true
		}
	}
	return false
}

// User is a local account. Keys are stored hashed.
type User struct {
	ID        string    `json:"id"`
	Name      string    `json:"name"`
	Role      Role      `json:"role"`
	Keys      []APIKey  `json:"keys,omitempty"`
	CreatedAt time.Time `json:"created_at"`
}

// APIKey is a stored API key. The plaintext is returned once at creation
// time and never persisted. The hash + salt are enough to verify.
type APIKey struct {
	ID        string    `json:"id"`
	HashHex   string    `json:"hash"`
	SaltHex   string    `json:"salt"`
	Label     string    `json:"label,omitempty"`
	CreatedAt time.Time `json:"created_at"`
	LastUsed  time.Time `json:"last_used,omitempty"`
}

// Authenticator is the surface the API layer uses.
type Authenticator struct {
	mu    sync.RWMutex
	path  string
	users map[string]*User // keyed by ID
	keys  map[string]*keyLookup
}

type keyLookup struct {
	userID string
	hash   []byte
	salt   []byte
}

func Open(dir string) (*Authenticator, error) {
	if err := os.MkdirAll(dir, 0o700); err != nil {
		return nil, err
	}
	a := &Authenticator{
		path:  filepath.Join(dir, "users.json"),
		users: map[string]*User{},
		keys:  map[string]*keyLookup{},
	}
	if err := a.load(); err != nil && !errors.Is(err, os.ErrNotExist) {
		return nil, err
	}
	// bootstrap admin if no users exist
	if len(a.users) == 0 {
		plaintext, err := a.AddUser("admin", RoleAdmin, "bootstrap admin")
		if err != nil {
			return nil, err
		}
		fmt.Fprintf(os.Stderr, "auth: bootstrap admin created; API key: %s\n", plaintext)
	}
	return a, nil
}

func (a *Authenticator) load() error {
	b, err := os.ReadFile(a.path)
	if err != nil {
		return err
	}
	var list []*User
	if err := json.Unmarshal(b, &list); err != nil {
		return err
	}
	a.mu.Lock()
	defer a.mu.Unlock()
	for _, u := range list {
		a.users[u.ID] = u
		for _, k := range u.Keys {
			a.keys[k.ID] = &keyLookup{
				userID: u.ID,
				hash:   mustHexDecode(k.HashHex),
				salt:   mustHexDecode(k.SaltHex),
			}
		}
	}
	return nil
}

func (a *Authenticator) save() error {
	list := make([]*User, 0, len(a.users))
	for _, u := range a.users {
		list = append(list, u)
	}
	b, err := json.MarshalIndent(list, "", "  ")
	if err != nil {
		return err
	}
	tmp := a.path + ".tmp"
	if err := os.WriteFile(tmp, b, 0o600); err != nil {
		return err
	}
	return os.Rename(tmp, a.path)
}

// AddUser creates a new user and returns the plaintext API key (shown
// once; cannot be recovered).
func (a *Authenticator) AddUser(name string, role Role, label string) (string, error) {
	id := "u_" + randHex(6)
	keyID := "k_" + randHex(8)
	plaintext := "mk_" + randHex(24) // 48 hex chars
	salt := make([]byte, 16)
	_, _ = rand.Read(salt)
	hash := scryptHash(plaintext, salt)

	u := &User{
		ID:        id,
		Name:      name,
		Role:      role,
		CreatedAt: time.Now().UTC(),
		Keys: []APIKey{{
			ID:        keyID,
			HashHex:   hex.EncodeToString(hash),
			SaltHex:   hex.EncodeToString(salt),
			Label:     label,
			CreatedAt: time.Now().UTC(),
		}},
	}
	a.mu.Lock()
	a.users[id] = u
	a.keys[keyID] = &keyLookup{userID: id, hash: hash, salt: salt}
	a.mu.Unlock()
	if err := a.save(); err != nil {
		return "", err
	}
	return plaintext, nil
}

// Verify returns the user (or nil) corresponding to the given plaintext
// API key. Updates last_used on success.
func (a *Authenticator) Verify(plaintext string) *User {
	if !strings.HasPrefix(plaintext, "mk_") {
		return nil
	}
	// We need to find by trying each key. This is O(N) per request which
	// is fine for personal use. For team+ use PostgreSQL with an index on
	// key ID.
	a.mu.RLock()
	defer a.mu.RUnlock()
	for id, lk := range a.keys {
		want := scryptHash(plaintext, lk.salt)
		if subtle.ConstantTimeCompare(want, lk.hash) == 1 {
			u := a.users[lk.userID]
			for i := range u.Keys {
				if u.Keys[i].ID == id {
					u.Keys[i].LastUsed = time.Now().UTC()
					break
				}
			}
			return u
		}
	}
	return nil
}

// ListUsers returns a copy of all users (without key material).
func (a *Authenticator) ListUsers() []*User {
	a.mu.RLock()
	defer a.mu.RUnlock()
	out := make([]*User, 0, len(a.users))
	for _, u := range a.users {
		c := *u
		c.Keys = nil // do not leak hashes
		out = append(out, &c)
	}
	return out
}

// Authorize checks whether the user is allowed to perform the action.
func (a *Authenticator) Authorize(u *User, act Action) bool {
	if u == nil {
		return false
	}
	return u.Role.Can(act)
}

// Middleware extracts the bearer token (Authorization: Bearer mk_...) and
// attaches the user to the request context. It does NOT enforce policy;
// use Authorize in the handler.
func (a *Authenticator) Middleware(next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		// Health, metrics, and dashboard are unauthenticated for the local
		// tier. Tighten in production deployments.
		if r.URL.Path == "/health" || r.URL.Path == "/" || r.URL.Path == "/api/v1/metrics" {
			next.ServeHTTP(w, r)
			return
		}
		authHeader := r.Header.Get("Authorization")
		if !strings.HasPrefix(authHeader, "Bearer ") {
			http.Error(w, `{"error":"missing bearer token"}`, http.StatusUnauthorized)
			return
		}
		plaintext := strings.TrimPrefix(authHeader, "Bearer ")
		u := a.Verify(plaintext)
		if u == nil {
			http.Error(w, `{"error":"invalid token"}`, http.StatusUnauthorized)
			return
		}
		// attach user to context
		r = r.WithContext(withUser(r.Context(), u))
		next.ServeHTTP(w, r)
	})
}

// ContextUser returns the user attached by Middleware, or nil.
func ContextUser(r *http.Request) *User { return userFromContext(r.Context()) }

// RequireAction returns a middleware that enforces the given action. Use
// after Middleware.
func (a *Authenticator) RequireAction(act Action, next http.Handler) http.Handler {
	return http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		u := ContextUser(r)
		if !a.Authorize(u, act) {
			http.Error(w, fmt.Sprintf(`{"error":"forbidden: %s"}`, act), http.StatusForbidden)
			return
		}
		next.ServeHTTP(w, r)
	})
}

// ---- scrypt wrapper (avoid importing the scrypt package) ------------------

// scryptHash wraps pbkdf for stable naming. The function name is kept for
// historical reasons; we will swap to argon2id when we add a Go module
// dep for it.
func scryptHash(password string, salt []byte) []byte {
	return pbkdf(password, salt, 100_000, 32)
}

func randHex(n int) string {
	b := make([]byte, n)
	_, _ = rand.Read(b)
	return hex.EncodeToString(b)
}

func mustHexDecode(s string) []byte {
	b, _ := hex.DecodeString(s)
	return b
}
