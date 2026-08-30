package auth

import (
	"net/http"
	"net/http/httptest"
	"strings"
	"testing"
)

func TestAddAndVerify(t *testing.T) {
	dir := t.TempDir()
	a, err := Open(dir)
	if err != nil {
		t.Fatal(err)
	}
	plain, err := a.AddUser("alice", RoleDeveloper, "test")
	if err != nil {
		t.Fatal(err)
	}
	if !strings.HasPrefix(plain, "mk_") {
		t.Errorf("bad prefix: %q", plain)
	}
	u := a.Verify(plain)
	if u == nil || u.Name != "alice" {
		t.Fatalf("verify failed: %+v", u)
	}
}

func TestVerify_Invalid(t *testing.T) {
	dir := t.TempDir()
	a, _ := Open(dir)
	if u := a.Verify("mk_notarealkey"); u != nil {
		t.Errorf("expected nil, got %+v", u)
	}
	if u := a.Verify("garbage"); u != nil {
		t.Errorf("expected nil for non-mk prefix, got %+v", u)
	}
}

func TestAuthorize_Policy(t *testing.T) {
	cases := []struct {
		role   Role
		action Action
		want   bool
	}{
		{RoleAdmin, ActionManageUsers, true},
		{RoleDeveloper, ActionManageUsers, false},
		{RoleViewer, ActionRunTask, false},
		{RoleDeveloper, ActionRunTask, true},
		{RoleViewer, ActionReadContext, true},
	}
	for _, c := range cases {
		got := c.role.Can(c.action)
		if got != c.want {
			t.Errorf("Can(%s, %s) = %v, want %v", c.role, c.action, got, c.want)
		}
	}
}

func TestMiddleware_RejectsMissingToken(t *testing.T) {
	dir := t.TempDir()
	a, _ := Open(dir)
	h := a.Middleware(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(200)
	}))
	rr := httptest.NewRecorder()
	req := httptest.NewRequest("GET", "/api/v1/tasks", nil)
	h.ServeHTTP(rr, req)
	if rr.Code != 401 {
		t.Errorf("expected 401, got %d", rr.Code)
	}
}

func TestMiddleware_AllowsValidToken(t *testing.T) {
	dir := t.TempDir()
	a, _ := Open(dir)
	plain, _ := a.AddUser("bob", RoleDeveloper, "test")
	h := a.Middleware(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		u := ContextUser(r)
		if u == nil || u.Name != "bob" {
			t.Errorf("user not attached: %+v", u)
		}
		w.WriteHeader(200)
	}))
	rr := httptest.NewRecorder()
	req := httptest.NewRequest("GET", "/api/v1/tasks", nil)
	req.Header.Set("Authorization", "Bearer "+plain)
	h.ServeHTTP(rr, req)
	if rr.Code != 200 {
		t.Errorf("expected 200, got %d body=%s", rr.Code, rr.Body.String())
	}
}

func TestMiddleware_HealthBypasses(t *testing.T) {
	dir := t.TempDir()
	a, _ := Open(dir)
	h := a.Middleware(http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(200)
	}))
	rr := httptest.NewRecorder()
	req := httptest.NewRequest("GET", "/health", nil)
	h.ServeHTTP(rr, req)
	if rr.Code != 200 {
		t.Errorf("health should bypass auth, got %d", rr.Code)
	}
}

func TestRequireAction_Blocks(t *testing.T) {
	dir := t.TempDir()
	a, _ := Open(dir)
	plain, _ := a.AddUser("carol", RoleViewer, "test")
	chain := a.Middleware(a.RequireAction(ActionRunTask, http.HandlerFunc(func(w http.ResponseWriter, r *http.Request) {
		w.WriteHeader(200)
	})))
	rr := httptest.NewRecorder()
	req := httptest.NewRequest("POST", "/api/v1/tasks", nil)
	req.Header.Set("Authorization", "Bearer "+plain)
	chain.ServeHTTP(rr, req)
	if rr.Code != 403 {
		t.Errorf("viewer should be blocked from RunTask, got %d", rr.Code)
	}
}
