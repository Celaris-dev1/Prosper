package qualitygate

import (
	"fmt"
	"os"
	"path/filepath"
	"regexp"
	"strings"
	"time"
)

// Result reports one pipeline run.
type Result struct {
	Pass       bool          `json:"pass"`
	Stages     []StageResult `json:"stages"`
	RiskScore  float64       `json:"risk_score"`
	Action     string        `json:"action"` // auto_commit | pull_request | reject
	Report     string        `json:"report"`
	DurationMS int64         `json:"duration_ms"`
}

type StageResult struct {
	Stage   string `json:"stage"`
	Pass    bool   `json:"pass"`
	Detail  string `json:"detail"`
	Skipped bool   `json:"skipped,omitempty"`
}

// Options configures a gate run.
type Options struct {
	WorkDir     string
	ChangedFiles []string
	SkipTests   bool
	// Tier selects the sandbox for command execution. Empty = process tier.
	Tier string
}

// Run executes the pipeline: static → tests → secrets → build → risk.
func Run(opts Options) *Result {
	start := time.Now()
	res := &Result{Pass: true}

	run := func(stage string, fn func() (string, error)) {
		detail, err := fn()
		sr := StageResult{Stage: stage, Detail: detail}
		if err != nil {
			sr.Pass = false
			sr.Detail = detail + "\n" + err.Error()
			res.Pass = false
		} else {
			sr.Pass = true
		}
		res.Stages = append(res.Stages, sr)
	}

	changed := opts.ChangedFiles
	if len(changed) == 0 {
		changed = detectChanged(opts.WorkDir)
	}

	run("static_analysis", func() (string, error) { return stageStatic(opts.WorkDir, changed) })

	if !opts.SkipTests && len(changed) > 0 {
		run("tests", func() (string, error) { return stageTests(opts.WorkDir) })
	} else {
		res.Stages = append(res.Stages, StageResult{Stage: "tests", Pass: true, Skipped: true, Detail: "no changed files or skipped"})
	}

	run("semantic_review", func() (string, error) { return stageSemantic(opts.WorkDir, changed) })

	securityFindings := 0
	_ = securityFindings
	run("security_scan", func() (string, error) {
		detail, n, err := stageSecrets(opts.WorkDir, changed)
		securityFindings = n
		if err != nil {
			return detail, err
		}
		if n > 0 {
			return detail, fmt.Errorf("%d secret/injection findings", n)
		}
		return detail, nil
	})

	run("build", func() (string, error) { return stageBuild(opts.WorkDir) })

	res.RiskScore = riskScore(changed, res)
	switch {
	case !res.Pass:
		res.Action = "reject"
	case res.RiskScore >= 0.7:
		res.Action = "reject"
	case res.RiskScore >= 0.3:
		res.Action = "pull_request"
	default:
		res.Action = "auto_commit"
	}

	var b strings.Builder
	for _, s := range res.Stages {
		status := "PASS"
		if s.Skipped {
			status = "SKIP"
		} else if !s.Pass {
			status = "FAIL"
		}
		fmt.Fprintf(&b, "[%s] %s — %s\n", status, s.Stage, firstLine(s.Detail))
	}
	fmt.Fprintf(&b, "risk_score=%.2f action=%s", res.RiskScore, res.Action)
	res.Report = b.String()
	res.DurationMS = time.Since(start).Milliseconds()
	return res
}

// ---- stage 1: static ---------------------------------------------------------

func stageStatic(dir string, changed []string) (string, error) {
	var msgs []string
	failed := false

	if fileExists(filepath.Join(dir, "package.json")) && commandExists("npx") {
		if hasScript(filepath.Join(dir, "package.json"), "lint") {
			out, err := runCmd(dir, 120, "npx", "eslint", ".")
			msgs = append(msgs, "eslint: "+summarize(out, err))
			if err != nil {
				failed = true
			}
		}
		if hasTS(filepath.Join(dir, "tsconfig.json")) && commandExists("npx") {
			out, err := runCmd(dir, 180, "npx", "tsc", "--noEmit")
			msgs = append(msgs, "tsc: "+summarize(out, err))
			if err != nil {
				failed = true
			}
		}
	}
	if fileExists(filepath.Join(dir, "go.mod")) && commandExists("go") {
		out, err := runCmd(dir, 120, "go", "vet", "./...")
		msgs = append(msgs, "go vet: "+summarize(out, err))
		if err != nil {
			failed = true
		}
	}
	if len(msgs) == 0 {
		return "no linters detected", nil
	}
	joined := strings.Join(msgs, "; ")
	if failed {
		return joined, fmt.Errorf("static analysis failed")
	}
	return joined, nil
}

// ---- stage 2: tests ------------------------------------------------------------

func stageTests(dir string) (string, error) {
	if fileExists(filepath.Join(dir, "go.mod")) && commandExists("go") {
		out, err := runCmd(dir, 300, "go", "test", "./...")
		if err != nil {
			return "go test: " + summarize(out, err), err
		}
		return "go test: ok", nil
	}
	if fileExists(filepath.Join(dir, "package.json")) && hasScript(filepath.Join(dir, "package.json"), "test") && commandExists("npm") {
		out, err := runCmd(dir, 300, "npm", "test", "--silent")
		if err != nil {
			return "npm test: " + summarize(out, err), err
		}
		return "npm test: ok", nil
	}
	if fileExists(filepath.Join(dir, "pytest.ini")) || fileExists(filepath.Join(dir, "pyproject.toml")) {
		if commandExists("python3") {
			out, err := runCmd(dir, 300, "python3", "-m", "pytest", "-q")
			if err != nil {
				return "pytest: " + summarize(out, err), err
			}
			return "pytest: ok", nil
		}
	}
	return "no test runner detected", nil
}

// ---- stage 4: secrets -----------------------------------------------------------

var secretPatterns = []struct {
	name string
	re   *regexp.Regexp
}{
	{"aws_key", regexp.MustCompile(`AKIA[0-9A-Z]{16}`)},
	{"github_pat", regexp.MustCompile(`ghp_[A-Za-z0-9]{36}`)},
	{"groq_key", regexp.MustCompile(`gsk_[A-Za-z0-9]{20,}`)},
	{"openai_key", regexp.MustCompile(`sk-[A-Za-z0-9]{20,}`)},
	{"nvapi_key", regexp.MustCompile(`nvapi-[A-Za-z0-9_\-]{20,}`)},
	{"private_key", regexp.MustCompile(`-----BEGIN (RSA|EC|OPENSSH|PGP) PRIVATE KEY-----`)},
	{"sql_injection", regexp.MustCompile(`(?i)(SELECT|INSERT|UPDATE|DELETE)\s.+\+\s*(req|params|body|user)`)},
	{"eval", regexp.MustCompile(`\beval\s*\(`)},
}

func stageSecrets(dir string, changed []string) (string, int, error) {
	findings := 0
	var files []string
	if len(changed) > 0 {
		for _, f := range changed {
			p := filepath.Join(dir, f)
			if fileExists(p) {
				files = append(files, p)
			}
		}
	} else {
		filepath.Walk(dir, func(path string, info os.FileInfo, err error) error {
			if err != nil || info.IsDir() {
				if info != nil && info.IsDir() && (info.Name() == ".git" || info.Name() == "node_modules") {
					return filepath.SkipDir
				}
				return nil
			}
			if info.Size() < 1<<20 {
				files = append(files, path)
			}
			return nil
		})
	}
	var hits []string
	for _, f := range files {
		data, err := os.ReadFile(f)
		if err != nil {
			continue
		}
		for _, sp := range secretPatterns {
			if sp.re.Match(data) {
				// skip .env files themselves and test fixtures for eval
				base := filepath.Base(f)
				if base == ".env" || strings.Contains(base, ".example") {
					continue
				}
				hits = append(hits, fmt.Sprintf("%s: %s", f, sp.name))
				findings++
			}
		}
	}
	if findings > 0 {
		return strings.Join(hits, "; "), findings, nil
	}
	return "clean", 0, nil
}

// ---- stage 5: build ----------------------------------------------------------------

func stageBuild(dir string) (string, error) {
	if fileExists(filepath.Join(dir, "go.mod")) && commandExists("go") {
		out, err := runCmd(dir, 300, "go", "build", "./...")
		if err != nil {
			return "go build: " + summarize(out, err), err
		}
		return "go build: ok", nil
	}
	if fileExists(filepath.Join(dir, "package.json")) && commandExists("npx") && fileExists(filepath.Join(dir, "tsconfig.json")) {
		out, err := runCmd(dir, 300, "npx", "tsc", "--noEmit")
		if err != nil {
			return "tsc: " + summarize(out, err), err
		}
		return "tsc: ok", nil
	}
	return "no build system detected", nil
}

// ---- risk scoring --------------------------------------------------------------------

func riskScore(changed []string, res *Result) float64 {
	complexity := float64(len(changed)) * 0.1
	security := 0.0
	for _, s := range res.Stages {
		if s.Stage == "security_scan" && !s.Pass {
			security = 0.8
		}
	}
	testRisk := 0.2
	for _, s := range res.Stages {
		if s.Stage == "tests" && s.Skipped {
			testRisk = 0.4 // untested changes riskier
		}
		if s.Stage == "tests" && s.Pass && !s.Skipped {
			testRisk = 0.0
		}
	}
	// v0.2: semantic review stage drives the `pattern` component. If the stage
	// ran and passed, low risk; if it ran and failed, high risk; if skipped,
	// default to a moderate baseline. The score from stageSemantic is the
	// best-Jaccard similarity of the new code's tokens against existing chunks.
	pattern := 0.3
	for _, s := range res.Stages {
		if s.Stage == "semantic_review" {
			if s.Skipped {
				pattern = 0.2
			} else if !s.Pass {
				pattern = 0.8
			} else {
				// 0..1, lower similarity = higher pattern risk
				pattern = 1.0 - semanticScore(s.Detail)
			}
		}
	}
	blast := 0.0
	for _, f := range changed {
		if strings.Contains(f, "auth") || strings.Contains(f, "payment") || strings.Contains(f, "security") {
			blast = 0.5
		}
	}
	score := 0.15*clamp01(complexity) + 0.20*testRisk + 0.25*clamp01(security) + 0.20*pattern + 0.20*blast
	return score
}

func clamp01(f float64) float64 {
	if f > 1 {
		return 1
	}
	if f < 0 {
		return 0
	}
	return f
}
