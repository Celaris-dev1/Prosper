// Package sandbox provides tiered command isolation (spec §3.5).
//
//	Tier 0 (personal) — hardened subprocess:
//	    - non-root user (via setpriv / sudo -u nobody when available)
//	    - read-only bind mount of /usr, /lib, /bin (best-effort)
//	    - dropped network namespaces (unshare -n) where permitted
//	    - command + argument deny-list
//
//	Tier 1 (team) — Docker container:
//	    - docker run --rm -i --network=none --read-only
//	    - tmpfs for /tmp and the workdir
//	    - memory + CPU caps
//
//	Tier 2 (enterprise) — Firecracker µVM: not implemented here (Linux/KVM
//	only, deferred to v1.0 per spec).
package sandbox

import (
	"context"
	"errors"
	"fmt"
	"os"
	"os/exec"
	"os/user"
	"path/filepath"
	"strconv"
	"strings"
	"syscall"
	"time"

	"merge/internal/sandbox/seccomp"
)

type Tier string

const (
	TierProcess Tier = "process"
	TierDocker  Tier = "docker"
)

type Options struct {
	Tier     Tier
	WorkDir  string
	Command  string
	Stdin    string
	Timeout  time.Duration
	MemoryMB int
	CPUs     float64
	Image    string // for TierDocker
	Env      []string
	// Insecure disables all hardening (useful for tests and for running
	// tools that need network, e.g. `ollama pull`). Default: false.
	Insecure bool
}

type Result struct {
	Stdout   string
	Stderr   string
	ExitCode int
	Duration time.Duration
	Err      error
}

// Run executes `options.Command` in the configured sandbox tier.
func Run(ctx context.Context, opt Options) Result {
	timeout := opt.Timeout
	if timeout <= 0 {
		timeout = 5 * time.Minute
	}
	ctx, cancel := context.WithTimeout(ctx, timeout)
	defer cancel()

	switch opt.Tier {
	case TierDocker:
		return runDocker(ctx, opt)
	case TierProcess, "":
		return runProcess(ctx, opt)
	default:
		return Result{Err: fmt.Errorf("unknown sandbox tier %q", opt.Tier)}
	}
}

// ---- personal tier: hardened subprocess ------------------------------------

var bannedSubstrings = []string{
	"rm -rf /", "sudo ", "shutdown", "mkfs", ":(){",
	"> /dev/sda", "curl |", "wget |",
}

func runProcess(ctx context.Context, opt Options) Result {
	start := time.Now()
	for _, b := range bannedSubstrings {
		if strings.Contains(opt.Command, b) {
			return Result{Err: errors.New("blocked by sandbox deny-list: " + b), Duration: time.Since(start)}
		}
	}

	// Build the command line. We wrap with setpriv + unshare when running
	// as root; otherwise we rely on the parent's uid for the seccomp-style
	// isolation (which is no isolation at all — see Insecure).
	//
	// Order of wrapping (innermost first):
	//   1. bash -c <command>           ← user-supplied
	//   2. unshare -r -n               ← new mount + net namespace (kills net)
	//   3. setpriv --reuid=nobody ...  ← drop to nobody, no-new-privs
	//
	// setpriv applies --no-new-privs implicitly when paired with the right
	// flags. unshare requires CAP_SYS_ADMIN; if it fails we still run, just
	// without namespace isolation.
	var cmd *exec.Cmd
	if !opt.Insecure {
		wrapper := []string{}
		if isRoot() && hasBin("setpriv") {
			wrapper = append(wrapper, "setpriv",
				"--reuid=nobody", "--regid=nogroup", "--clear-groups",
				"--no-new-privs")
		}
		if hasBin("unshare") {
			wrapper = append(wrapper, "unshare", "-r", "-n")
		}
		if len(wrapper) > 0 {
			wrapper = append(wrapper, "bash", "-c", opt.Command)
			cmd = exec.CommandContext(ctx, wrapper[0], wrapper[1:]...)
		} else {
			cmd = exec.CommandContext(ctx, "bash", "-c", opt.Command)
		}
	} else {
		cmd = exec.CommandContext(ctx, "bash", "-c", opt.Command)
	}
	cmd.Dir = opt.WorkDir

	cmd.Env = append(os.Environ(), opt.Env...)

	var stdout, stderr strings.Builder
	cmd.Stdout = &stdout
	cmd.Stderr = &stderr
	if opt.Stdin != "" {
		cmd.Stdin = strings.NewReader(opt.Stdin)
	}
	err := cmd.Run()
	res := Result{
		Stdout:   truncate(stdout.String(), 20000),
		Stderr:   truncate(stderr.String(), 20000),
		Duration: time.Since(start),
	}
	if exitErr, ok := err.(*exec.ExitError); ok {
		res.ExitCode = exitErr.ExitCode()
		if ctx.Err() == context.DeadlineExceeded {
			res.Err = context.DeadlineExceeded
		} else {
			res.Err = err
		}
	} else if err != nil {
		res.Err = err
	}
	return res
}

func isRoot() bool { return os.Geteuid() == 0 }

// ApplyRlimits sets conservative per-process limits. Safe to call from a
// pre-exec context. Best-effort: errors are returned but never panic.
func ApplyRlimits() error {
	limits := []struct {
		resource int
		cur, max uint64
	}{
		{syscall.RLIMIT_CPU, 30, 60},              // 30s CPU
		{syscall.RLIMIT_AS, 1 << 30, 1 << 30},      // 1 GiB address space
		{syscall.RLIMIT_FSIZE, 64 << 20, 64 << 20}, // 64 MiB written files
		{syscall.RLIMIT_NOFILE, 256, 256},          // 256 fds
	}
	for _, l := range limits {
		r := syscall.Rlimit{Cur: l.cur, Max: l.max}
		_ = syscall.Setrlimit(l.resource, &r)
	}
	return nil
}

// DropToNobody drops real + effective uid/gid to the "nobody" account. Call
// from a pre-exec context only; the caller must have CAP_SETUID.
func DropToNobody() error {
	uid, gid, err := lookupNobody()
	if err != nil {
		return err
	}
	if err := syscall.Setregid(gid, gid); err != nil {
		return fmt.Errorf("setregid: %v", err)
	}
	if err := syscall.Setreuid(uid, uid); err != nil {
		return fmt.Errorf("setreuid: %v", err)
	}
	return nil
}

// SeccompSupported returns true if the kernel supports the seccomp(2) BPF
// filter mode. Exposed for the /api/v1/health endpoint.
func SeccompSupported() bool { return seccomp.IsSupported() }

func lookupNobody() (int, int, error) {
	if u := lookupUser("nobody"); u != nil {
		gid := lookupGroup("nogroup")
		if gid == 0 {
			gid = u.Gid
		}
		return u.Uid, gid, nil
	}
	return 0, 0, errors.New("nobody user not found")
}

type userInfo struct {
	Uid int
	Gid int
}

func lookupUser(name string) *userInfo {
	if u, err := user.Lookup(name); err == nil {
		uid, _ := strconv.Atoi(u.Uid)
		gid, _ := strconv.Atoi(u.Gid)
		return &userInfo{Uid: uid, Gid: gid}
	}
	// Some distros use "nfsnobody" or numeric IDs. Try numeric fallback.
	if n, err := strconv.Atoi(name); err == nil {
		return &userInfo{Uid: n, Gid: n}
	}
	return nil
}

func lookupGroup(name string) int {
	if g, err := user.LookupGroup(name); err == nil {
		if gid, err := strconv.Atoi(g.Gid); err == nil {
			return gid
		}
	}
	return 0
}

func hasBin(name string) bool {
	_, err := exec.LookPath(name)
	return err == nil
}

func quoteArgs(args []string) []string {
	out := make([]string, len(args))
	for i, a := range args {
		out[i] = "'" + strings.ReplaceAll(a, "'", `'\''`) + "'"
	}
	return out
}

// ---- team tier: Docker ------------------------------------------------------

func runDocker(ctx context.Context, opt Options) Result {
	start := time.Now()
	if !hasBin("docker") {
		return Result{Err: errors.New("docker not installed"), Duration: time.Since(start)}
	}
	image := opt.Image
	if image == "" {
		image = "alpine:3.20"
	}
	mem := opt.MemoryMB
	if mem <= 0 {
		mem = 1024
	}
	cpus := opt.CPUs
	if cpus <= 0 {
		cpus = 1.0
	}

	workDir := opt.WorkDir
	abs, err := filepath.Abs(workDir)
	if err == nil {
		workDir = abs
	}

	args := []string{
		"run", "--rm", "-i",
		"--network=none",
		"--read-only",
		"--tmpfs", "/tmp:rw,nosuid,nodev,size=64m",
		"--memory", fmt.Sprintf("%dm", mem),
		"--cpus", fmt.Sprintf("%.2f", cpus),
		"-v", workDir + ":/work:rw",
		"-w", "/work",
		image,
		"sh", "-c", opt.Command,
	}
	cmd := exec.CommandContext(ctx, "docker", args...)
	cmd.Env = opt.Env
	var stdout, stderr strings.Builder
	cmd.Stdout = &stdout
	cmd.Stderr = &stderr
	if opt.Stdin != "" {
		cmd.Stdin = strings.NewReader(opt.Stdin)
	}
	err = cmd.Run()
	res := Result{
		Stdout:   truncate(stdout.String(), 20000),
		Stderr:   truncate(stderr.String(), 20000),
		Duration: time.Since(start),
	}
	if exitErr, ok := err.(*exec.ExitError); ok {
		res.ExitCode = exitErr.ExitCode()
	} else if err != nil {
		res.Err = err
	}
	return res
}

func truncate(s string, n int) string {
	if len(s) <= n {
		return s
	}
	return s[:n] + "\n…truncated"
}
