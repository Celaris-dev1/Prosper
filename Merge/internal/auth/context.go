package auth

import (
	"context"
	"net/http"
)

type ctxKey int

const (
	userKey ctxKey = iota
)

func withUser(ctx context.Context, u *User) context.Context {
	return context.WithValue(ctx, userKey, u)
}

func userFromContext(ctx context.Context) *User {
	v, _ := ctx.Value(userKey).(*User)
	return v
}

// ContextUser is re-exported here for tests that need the helper from
// outside the auth package.
var _ = http.Request{}
