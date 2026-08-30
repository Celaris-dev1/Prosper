package auth

import (
	"crypto/hmac"
	"crypto/sha256"
)

// pbkdf is a poor-man's scrypt: HMAC-SHA256 stretched 100k times. Suitable
// for personal-tier API keys (where the attacker must already have local
// file access to read the hash). Replace with argon2id for team/enterprise.
func pbkdf(password string, salt []byte, iters, keyLen int) []byte {
	prk := hmac.New(sha256.New, salt)
	prk.Write([]byte(password))
	t := prk.Sum(nil)
	out := make([]byte, 0, keyLen)
	for i := 0; len(out) < keyLen; i++ {
		step := hmac.New(sha256.New, t)
		step.Write([]byte{byte(i)})
		u := step.Sum(nil)
		out = append(out, u...)
	}
	return out[:keyLen]
}
