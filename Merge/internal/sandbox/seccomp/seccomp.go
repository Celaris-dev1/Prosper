//go:build linux

// Package seccomp installs a BPF filter that blocks network syscalls, ptrace,
// and a handful of dangerous calls (reboot, mount, kexec_load, etc.).
//
// The filter is loaded via the seccomp(2) syscall with SECCOMP_MODE_FILTER
// from inside the child process (between fork and exec). This is a
// hand-rolled BPF program (no libseccomp dependency).
//
// Defense-in-depth only. The hardened subprocess tier is spec §3.5: "no-
// network, non-root, read-only FS, seccomp where available".
package seccomp

import (
	"fmt"
	"syscall"
	"unsafe"
)

const (
	SECCOMP_SET_MODE_FILTER = 1
	PR_SET_NO_NEW_PRIVS     = 38
)

type sockFilter struct {
	Code uint16
	Jt   uint8
	Jf   uint8
	K    uint32
}

type sockFprog struct {
	Len    uint16
	_      [6]byte
	Filter *sockFilter
}

const (
	BPF_LD  = 0x00
	BPF_JMP = 0x05
	BPF_RET = 0x06
	BPF_W   = 0x00
	BPF_ABS = 0x20
	BPF_JEQ = 0x10
	BPF_K   = 0x00

	BPF_RET_ALLOW = 0x7fff0000
	BPF_RET_ERRNO = 0x00050000
	EPERM_K       = 1 & 0x7fff
)

const (
	AUDIT_ARCH_X86_64  = 0xC000003E
	AUDIT_ARCH_AARCH64 = 0xC00000B7
)

// blocked syscall numbers (x86_64). On non-x86_64 the filter still loads
// but the arch check makes every syscall pass — extend per-arch when needed.
var blockedX86_64 = map[int]bool{
	syscall.SYS_SOCKET:      true,
	syscall.SYS_CONNECT:     true,
	syscall.SYS_BIND:        true,
	syscall.SYS_ACCEPT:      true,
	syscall.SYS_ACCEPT4:     true,
	syscall.SYS_SENDTO:      true,
	syscall.SYS_RECVFROM:    true,
	syscall.SYS_SENDMSG:     true,
	syscall.SYS_RECVMSG:     true,
	syscall.SYS_SHUTDOWN:    true,
	syscall.SYS_LISTEN:      true,
	syscall.SYS_GETSOCKNAME: true,
	syscall.SYS_GETPEERNAME: true,
	syscall.SYS_SETSOCKOPT:  true,
	syscall.SYS_GETSOCKOPT:  true,
	syscall.SYS_PTRACE:      true,
	syscall.SYS_MOUNT:       true,
	syscall.SYS_UMOUNT2:     true,
	syscall.SYS_REBOOT:      true,
	syscall.SYS_INIT_MODULE: true,
	syscall.SYS_PERSONALITY: true,
	syscall.SYS_KEXEC_LOAD:  true,
}

// Install is a pre-exec hook. It must be called from inside the child
// process between fork and exec (i.e. inside os/exec.Cmd.PreExec). It:
//  1. Sets PR_SET_NO_NEW_PRIVS (prevents re-elevation via suid).
//  2. Installs the BPF filter.
//
// Returning an error aborts the exec.
func Install() error {
	if _, _, errno := syscall.Syscall(syscall.SYS_PRCTL, PR_SET_NO_NEW_PRIVS, 1, 0); errno != 0 {
		return fmt.Errorf("prctl(PR_SET_NO_NEW_PRIVS): %v", errno)
	}
	prog := buildProgram()
	fprog := sockFprog{Len: uint16(len(prog)), Filter: &prog[0]}
	_, _, errno := syscall.Syscall(
		317, // SYS_SECCOMP on x86_64
		uintptr(SECCOMP_SET_MODE_FILTER),
		0,
		uintptr(unsafe.Pointer(&fprog)),
	)
	if errno != 0 {
		return fmt.Errorf("seccomp: %v", errno)
	}
	return nil
}

// IsSupported probes the running kernel by attempting to install a no-op
// filter in-process. This mutates the parent's syscall surface, so callers
// should call it once at startup before serving requests. After Install()
// succeeds once, all subsequent calls succeed in the same process.
func IsSupported() bool {
	prog := []sockFilter{{Code: BPF_RET | BPF_K, K: BPF_RET_ALLOW}}
	fprog := sockFprog{Len: uint16(len(prog)), Filter: &prog[0]}
	_, _, errno := syscall.Syscall(
		317, uintptr(SECCOMP_SET_MODE_FILTER), 0, uintptr(unsafe.Pointer(&fprog)),
	)
	return errno == 0
}

func buildProgram() []sockFilter {
	prog := []sockFilter{
		{Code: BPF_LD | BPF_W | BPF_ABS, K: 4},                         // arch
		{Code: BPF_JMP | BPF_JEQ | BPF_K, Jt: 1, Jf: 0, K: AUDIT_ARCH_X86_64},
		{Code: BPF_RET | BPF_K, K: BPF_RET_ERRNO | EPERM_K}, // wrong arch → kill
		{Code: BPF_LD | BPF_W | BPF_ABS, K: 0},               // nr
	}
	for nr := range blockedX86_64 {
		prog = append(prog, sockFilter{
			Code: BPF_JMP | BPF_JEQ | BPF_K,
			Jt:   0, Jf: 1, K: uint32(nr),
		})
		prog = append(prog, sockFilter{
			Code: BPF_RET | BPF_K, K: BPF_RET_ERRNO | EPERM_K,
		})
	}
	prog = append(prog, sockFilter{Code: BPF_RET | BPF_K, K: BPF_RET_ALLOW})
	return prog
}
