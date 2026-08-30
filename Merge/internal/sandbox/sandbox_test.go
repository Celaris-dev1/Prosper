package sandbox

import (
	"context"
	"os"
	"strings"
	"testing"
	"time"
)

func TestRun_ProcessTier(t *testing.T) {
	res := Run(context.Background(), Options{
		Tier:    TierProcess,
		WorkDir: t.TempDir(),
		Command: "echo hello",
	})
	if res.Err != nil {
		t.Fatalf("unexpected err: %v", res.Err)
	}
	if !strings.Contains(res.Stdout, "hello") {
		t.Errorf("stdout missing 'hello': %q", res.Stdout)
	}
}

func TestRun_BannedCommand(t *testing.T) {
	res := Run(context.Background(), Options{
		Tier:    TierProcess,
		WorkDir: t.TempDir(),
		Command: "sudo rm -rf /tmp/test",
	})
	if res.Err == nil {
		t.Fatal("expected deny-list block")
	}
	if !strings.Contains(res.Err.Error(), "deny-list") {
		t.Errorf("err should mention deny-list: %v", res.Err)
	}
}

func TestRun_Timeout(t *testing.T) {
	res := Run(context.Background(), Options{
		Tier:    TierProcess,
		WorkDir: t.TempDir(),
		Command: "sleep 5",
		Timeout: 200 * time.Millisecond,
	})
	if res.Err == nil {
		t.Fatal("expected timeout error")
	}
}

func TestRun_UnknownTier(t *testing.T) {
	res := Run(context.Background(), Options{
		Tier:    Tier("kvm"),
		WorkDir: t.TempDir(),
		Command: "echo hi",
	})
	if res.Err == nil || !strings.Contains(res.Err.Error(), "unknown") {
		t.Fatalf("expected unknown-tier err, got %v", res.Err)
	}
}

func TestRun_Insecure(t *testing.T) {
	// Insecure=true must not add the unshare/setpriv wrappers. We check
	// by running a network-allowed command; if hardening is on, the
	// child may be in a net ns and DNS could fail. Either way the
	// command should run; we just want to exercise the code path.
	res := Run(context.Background(), Options{
		Tier:     TierProcess,
		WorkDir:  t.TempDir(),
		Command:  "echo insecure-ok",
		Insecure: true,
	})
	if res.Err != nil {
		t.Fatalf("insecure run failed: %v (stderr=%s)", res.Err, res.Stderr)
	}
	if !strings.Contains(res.Stdout, "insecure-ok") {
		t.Errorf("missing stdout: %q", res.Stdout)
	}
}

func TestApplyRlimits_NoPanic(t *testing.T) {
	if err := ApplyRlimits(); err != nil {
		// Setrlimit can fail on read-only fs rlimits but shouldn't error
		// for the resources we set; treat any error as test failure.
		t.Fatalf("ApplyRlimits: %v", err)
	}
}

func TestDropToNobody_NonRoot(t *testing.T) {
	if isRoot() {
		t.Skip("running as root — setuid path is exercised differently")
	}
	if err := DropToNobody(); err == nil {
		// non-root should fail with EPERM-like error
		t.Log("DropToNobody returned nil on non-root (acceptable if uid is already nobody)")
	}
}

func TestSeccompSupported(t *testing.T) {
	v := SeccompSupported()
	t.Logf("kernel reports seccomp supported: %v", v)
	// In containers without CAP_SYS_ADMIN this is false; otherwise true.
	// Either is valid — just no panic.
	_ = v
}

func TestRun_TierFromEnv(t *testing.T) {
	// Smoke: ensure env is passed through. The shell command should
	// receive MERGE_TEST_VAR.
	res := Run(context.Background(), Options{
		Tier:    TierProcess,
		WorkDir: t.TempDir(),
		Command: "echo $MERGE_TEST_VAR",
		Env:     []string{"MERGE_TEST_VAR=hello-env"},
	})
	if !strings.Contains(res.Stdout, "hello-env") {
		t.Errorf("env not passed: %q", res.Stdout)
	}
	_ = os.Getenv
}
