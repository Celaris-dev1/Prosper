package qualitygate

import (
	"bytes"
	"context"
	"encoding/json"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strings"
	"time"

	"merge/internal/sandbox"
)

var sandboxTier = sandbox.TierProcess

// SetSandboxTier changes the tier used by runCmd. Call once at startup.
func SetSandboxTier(t sandbox.Tier) { sandboxTier = t }

func fileExists(p string) bool {
	info, err := os.Stat(p)
	return err == nil && !info.IsDir()
}

func commandExists(name string) bool {
	_, err := exec.LookPath(name)
	return err == nil
}

func hasScript(pkgJSON, script string) bool {
	b, err := os.ReadFile(pkgJSON)
	if err != nil {
		return false
	}
	var pkg struct {
		Scripts map[string]string `json:"scripts"`
	}
	if json.Unmarshal(b, &pkg) != nil {
		return false
	}
	_, ok := pkg.Scripts[script]
	return ok
}

func hasTS(tsconfig string) bool { return fileExists(tsconfig) }

func runCmd(dir string, timeoutSec int, name string, args ...string) (string, error) {
	if sandboxTier == sandbox.TierDocker {
		// compose the command as a shell line so the docker sandbox can run it
		cmd := fmt.Sprintf("%s %s", name, strings.Join(args, " "))
		res := sandbox.Run(context.Background(), sandbox.Options{
			Tier:    sandbox.TierDocker,
			WorkDir: dir,
			Command: cmd,
			Timeout: time.Duration(timeoutSec) * time.Second,
		})
		out := res.Stdout
		if res.Stderr != "" {
			out += "\n" + res.Stderr
		}
		return out, res.Err
	}
	ctx, cancel := contextWithTimeout(timeoutSec)
	defer cancel()
	cmd := exec.CommandContext(ctx, name, args...)
	cmd.Dir = dir
	var out bytes.Buffer
	cmd.Stdout = &out
	cmd.Stderr = &out
	err := cmd.Run()
	return out.String(), err
}

func summarize(out string, err error) string {
	s := strings.TrimSpace(out)
	if len(s) > 200 {
		s = s[:200] + "…"
	}
	if s == "" {
		s = "no output"
	}
	if err != nil {
		return s + " (failed)"
	}
	return s
}

func firstLine(s string) string {
	s = strings.TrimSpace(s)
	if i := strings.IndexByte(s, '\n'); i >= 0 {
		return s[:i]
	}
	return s
}

// detectChanged falls back to files modified in the last 24h.
func detectChanged(dir string) []string {
	var changed []string
	cutoff := time.Now().Add(-24 * time.Hour)
	filepath.Walk(dir, func(path string, info os.FileInfo, err error) error {
		if err != nil {
			return nil
		}
		if info.IsDir() {
			n := info.Name()
			if n == ".git" || n == "node_modules" || n == "dist" {
				return filepath.SkipDir
			}
			return nil
		}
		if info.ModTime().After(cutoff) {
			rel, _ := filepath.Rel(dir, path)
			changed = append(changed, rel)
		}
		return nil
	})
	return changed
}
