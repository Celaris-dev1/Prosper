package contextengine

import (
	"path/filepath"
	"regexp"
	"sort"
	"strings"
	"time"
)

// v0.2: brace-balanced symbol extraction. Each chunk represents exactly one
// declaration (function, method, class, struct, interface, type, const block)
// plus its leading doc comment and its entire body. This is a hand-rolled
// approximation of what tree-sitter gives us; the spec defers real tree-sitter
// to v0.2+ but lists "language-aware symbol extraction (regex/Heuristic per
// language)" as the v0.1 baseline — we now have a real boundary detector and
// multi-line header support, which materially improves chunk quality without
// the dependency.
//
// When go-tree-sitter is available, swap extractChunks for an AST walker
// keeping the same Chunk shape (no callers need to change).

type symbolSpan struct {
	kind  string // function, method, class, struct, interface, type, const, namespace
	name  string
	start int // line index, 0-based
	end   int // line index, 0-based, inclusive
}

// extractChunks splits a file into per-symbol chunks.
func extractChunks(src, relPath, lang string, mod time.Time) []Chunk {
	lines := strings.Split(src, "\n")
	spans := findSpans(lines, lang)
	if len(spans) == 0 {
		// config / docs / unsupported language — single chunk fallback
		if len(src) < 8000 {
			return []Chunk{{
				Path: relPath, Symbol: filepath.Base(relPath), Kind: "section",
				Language: lang, Content: src, LineStart: 1, Modified: mod,
			}}
		}
		return nil
	}
	// sort + dedupe (some languages produce nested spans; keep outermost)
	sort.Slice(spans, func(i, j int) bool { return spans[i].start < spans[j].start })
	spans = mergeNested(spans)

	var chunks []Chunk
	for _, s := range spans {
		// include 4 lines of context above (doc comment / blank line)
		ctxStart := s.start - 4
		if ctxStart < 0 {
			ctxStart = 0
		}
		// cap chunk size at 250 lines
		end := s.end
		if end-s.start > 250 {
			end = s.start + 250
		}
		content := strings.Join(lines[ctxStart:end+1], "\n")
		chunks = append(chunks, Chunk{
			Path:      relPath,
			Symbol:    s.name,
			Kind:      s.kind,
			Language:  lang,
			Content:   content,
			LineStart: ctxStart + 1,
			Modified:  mod,
		})
	}
	return chunks
}

// mergeNested removes spans fully contained in another span.
func mergeNested(in []symbolSpan) []symbolSpan {
	out := in[:0]
	for i, s := range in {
		contained := false
		for j, t := range in {
			if i == j {
				continue
			}
			if t.start <= s.start && s.end <= t.end {
				contained = true
				break
			}
		}
		if !contained {
			out = append(out, s)
		}
	}
	return out
}

// findSpans dispatches to the language-specific extractor.
func findSpans(lines []string, lang string) []symbolSpan {
	switch lang {
	case "go":
		return spansGo(lines)
	case "typescript", "javascript":
		return spansTSJS(lines, lang)
	case "python":
		return spansPython(lines)
	default:
		return nil
	}
}

// ---- Go --------------------------------------------------------------------

var goHeader = regexp.MustCompile(
	`^(?P<kind>func|method|type|struct|interface|const|var)\s+` +
		`(?:\([^)]*\)\s+)?` + // optional receiver
		`(?P<name>[A-Za-z_]\w*)`,
)

func spansGo(lines []string) []symbolSpan {
	var out []symbolSpan
	for i, ln := range lines {
		ln = strings.TrimRight(ln, " \t")
		if m := goHeader.FindStringSubmatch(ln); m != nil {
			kind := m[1]
			if kind == "func" && strings.HasPrefix(strings.TrimSpace(ln), "func (") {
				kind = "method"
			} else if kind == "func" {
				kind = "function"
			}
			if kind == "type" {
				// disambiguate: `type X struct`, `type X interface`, `type X = ...`
				rest := strings.TrimSpace(ln)[len("type"):]
				if strings.Contains(rest, " struct") || strings.HasPrefix(rest, "struct ") {
					kind = "struct"
				} else if strings.Contains(rest, " interface") || strings.HasPrefix(rest, "interface ") {
					kind = "interface"
				} else {
					kind = "type"
				}
			}
			open := strings.Index(ln, "{")
			if open < 0 {
				// single-line (e.g. `type X = pkg.Y`) — skip body scan
				out = append(out, symbolSpan{kind: kind, name: m[2], start: i, end: i})
				continue
			}
			end := findBraceEnd(lines, i, open)
			if end < 0 {
				continue
			}
			out = append(out, symbolSpan{kind: kind, name: m[2], start: i, end: end})
		}
	}
	return out
}

// ---- TypeScript / JavaScript ------------------------------------------------

// Matches: function f(, async function f(, export function f(, export default function f(,
// class C, class C extends, interface I, type T =, enum E, const X = ..., let X = ...
var tsjsHeader = regexp.MustCompile(
	`^(?:export\s+(?:default\s+)?)?(?:async\s+)?` +
		`(?P<kind>function|class|interface|type|enum|const|let|var)\s+` +
		`(?P<name>[A-Za-z_$][\w$]*)`,
)

func spansTSJS(lines []string, _ string) []symbolSpan {
	var out []symbolSpan
	for i, ln := range lines {
		ln = strings.TrimRight(ln, " \t")
		if m := tsjsHeader.FindStringSubmatch(ln); m != nil {
			kind := m[1]
			// class methods are inside the class — skip top-level method-shaped decls
			if kind == "function" && strings.HasPrefix(strings.TrimSpace(ln), "function") &&
				strings.Contains(ln, "{") {
				// ok, body follows
			}
			open := strings.Index(ln, "{")
			// some `const x = () => {` or `const x = function() {` shapes
			if open < 0 {
				// try to find a body on subsequent lines
				for j := i + 1; j < len(lines) && j < i+5; j++ {
					if strings.Contains(lines[j], "{") {
						open = len(lines[i]) + 1
						end := findBraceEnd(lines, j, strings.Index(lines[j], "{"))
						if end < 0 {
							continue
						}
						out = append(out, symbolSpan{kind: "function", name: m[2], start: i, end: end})
						break
					}
				}
				continue
			}
			end := findBraceEnd(lines, i, open)
			if end < 0 {
				continue
			}
			if kind == "const" || kind == "let" || kind == "var" {
				kind = "function"
			}
			out = append(out, symbolSpan{kind: kind, name: m[2], start: i, end: end})
		}
	}
	return out
}

// ---- Python -----------------------------------------------------------------

var pyHeader = regexp.MustCompile(
	`^([ \t]*)(?:async\s+)?def\s+([A-Za-z_]\w*)|` +
		`^([ \t]*)class\s+([A-Za-z_]\w*)`,
)

func spansPython(lines []string) []symbolSpan {
	var out []symbolSpan
	for i, ln := range lines {
		ln = strings.TrimRight(ln, " \t")
		m := pyHeader.FindStringSubmatch(ln)
		if m == nil {
			continue
		}
		var indent int
		var kind, name string
		if m[2] != "" {
			indent = len(m[1])
			kind = "function"
			name = m[2]
		} else {
			indent = len(m[3])
			kind = "class"
			name = m[4]
		}
		// body extends to the next line with indent <= current def's indent
		end := len(lines) - 1
		for j := i + 1; j < len(lines); j++ {
			t := strings.TrimLeft(lines[j], " \t")
			if t == "" {
				continue
			}
			curIndent := len(lines[j]) - len(t)
			if curIndent <= indent {
				end = j - 1
				break
			}
		}
		out = append(out, symbolSpan{kind: kind, name: name, start: i, end: end})
	}
	return out
}

// findBraceEnd returns the line index of the closing `}` for a brace opened on
// `openLine` at byte offset `openCol`. Handles nested braces, strings, and
// line/block comments for both Go and TS/JS.
func findBraceEnd(lines []string, openLine, openCol int) int {
	depth := 0
	for i := openLine; i < len(lines); i++ {
		s := lines[i]
		start := 0
		if i == openLine {
			start = openCol
		}
		j := start
		for j < len(s) {
			c := s[j]
			// line comment
			if c == '/' && j+1 < len(s) && s[j+1] == '/' {
				break
			}
			// block comment
			if c == '/' && j+1 < len(s) && s[j+1] == '*' {
				k := j + 2
				for k < len(s)-1 && !(s[k] == '*' && s[k+1] == '/') {
					k++
				}
				j = k + 2
				continue
			}
			// string literals
			if c == '"' || c == '\'' || c == '`' {
				quote := c
				j++
				for j < len(s) {
					if s[j] == '\\' && j+1 < len(s) {
						j += 2
						continue
					}
					if s[j] == quote {
						j++
						break
					}
					j++
				}
				continue
			}
			if c == '{' {
				depth++
			} else if c == '}' {
				depth--
				if depth == 0 {
					return i
				}
			}
			j++
		}
	}
	return -1
}
