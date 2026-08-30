package qualitygate

import (
	"bufio"
	"fmt"
	"os"
	"path/filepath"
	"sort"
	"strings"
)

// semanticThreshold is the minimum Jaccard similarity required for the new
// code to "look like" the rest of the codebase. Spec §3.4: score < 0.45 → fail.
const semanticThreshold = 0.45

// stageSemantic compares the new code's token shingles against the rest of
// the workdir. v0.2: shingled-token Jaccard. v0.3+: swap for ONNX/BGE-small
// embeddings (see spec §3.3). Returns a pass/fail based on the best
// similarity, and embeds the score in the detail string so the risk formula
// can read it back.
func stageSemantic(dir string, changed []string) (string, error) {
	if len(changed) == 0 {
		return "no changed files", nil
	}
	// build shingles for changed files
	newShingles := map[string]struct{}{}
	for _, f := range changed {
		data, err := os.ReadFile(filepath.Join(dir, f))
		if err != nil {
			continue
		}
		for _, s := range shingles(string(data)) {
			newShingles[s] = struct{}{}
		}
	}
	if len(newShingles) == 0 {
		return "empty changed files", nil
	}
	// build shingles for the rest of the repo
	existingShingles := map[string]struct{}{}
	changedSet := map[string]bool{}
	for _, f := range changed {
		changedSet[f] = true
	}
	filepath.Walk(dir, func(p string, info os.FileInfo, err error) error {
		if err != nil || info.IsDir() {
			if info != nil && info.IsDir() {
				if info.Name() == ".git" || info.Name() == "node_modules" || info.Name() == "vendor" {
					return filepath.SkipDir
				}
			}
			return nil
		}
		rel, _ := filepath.Rel(dir, p)
		if changedSet[rel] {
			return nil
		}
		if info.Size() > 1<<20 {
			return nil
		}
		f, err := os.Open(p)
		if err != nil {
			return nil
		}
		defer f.Close()
		sc := bufio.NewScanner(f)
		sc.Buffer(make([]byte, 64*1024), 1<<20)
		var buf strings.Builder
		for sc.Scan() {
			buf.WriteString(sc.Text())
			buf.WriteByte('\n')
		}
		for _, s := range shingles(buf.String()) {
			existingShingles[s] = struct{}{}
		}
		return nil
	})
	if len(existingShingles) == 0 {
		// empty repo → vacuously passes (nothing to compare against)
		return "score=1.00 (empty repo baseline)", nil
	}
	// best match: % of new shingles that exist in the existing set
	hits := 0
	for s := range newShingles {
		if _, ok := existingShingles[s]; ok {
			hits++
		}
	}
	score := float64(hits) / float64(len(newShingles))
	detail := fmt.Sprintf("score=%.2f hits=%d/%d threshold=%.2f", score, hits, len(newShingles), semanticThreshold)
	if score < semanticThreshold {
		return detail, fmt.Errorf("semantic similarity %.2f below threshold %.2f", score, semanticThreshold)
	}
	return detail, nil
}

// semanticScore parses a "score=0.NN …" detail produced by stageSemantic.
// Returns 0 if the detail can't be parsed.
func semanticScore(detail string) float64 {
	for _, f := range strings.Fields(detail) {
		if strings.HasPrefix(f, "score=") {
			var s float64
			fmt.Sscanf(f, "score=%f", &s)
			if s > 1 {
				s = 1
			}
			if s < 0 {
				s = 0
			}
			return s
		}
	}
	return 0
}

// shingles tokenizes text and produces sorted 2-shingles. Whitespace + common
// punctuation are separators; tokens are lower-cased. 2-shingles give a good
// balance between specificity and recall for short functions.
func shingles(text string) []string {
	tokens := tokenizeShingle(text)
	if len(tokens) < 2 {
		return nil
	}
	out := make([]string, 0, len(tokens)-1)
	for i := 0; i+2 <= len(tokens); i++ {
		out = append(out, tokens[i]+" "+tokens[i+1])
	}
	sort.Strings(out)
	return out
}

func tokenizeShingle(s string) []string {
	var out []string
	var cur strings.Builder
	flush := func() {
		if cur.Len() > 0 {
			out = append(out, strings.ToLower(cur.String()))
			cur.Reset()
		}
	}
	for _, r := range s {
		switch {
		case r >= 'a' && r <= 'z', r >= 'A' && r <= 'Z', r >= '0' && r <= '9', r == '_':
			cur.WriteRune(r)
		default:
			flush()
		}
	}
	flush()
	return out
}
