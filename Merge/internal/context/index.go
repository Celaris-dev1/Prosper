package contextengine

import (
	"regexp"
	"strings"
	"sync"
	
	"unicode"
)

var regexCache = sync.Map{}

func getRegex(pat string) *regexp.Regexp {
	if v, ok := regexCache.Load(pat); ok {
		return v.(*regexp.Regexp)
	}
	re, err := regexp.Compile(pat)
	if err != nil {
		regexCache.Store(pat, (*regexp.Regexp)(nil))
		return nil
	}
	regexCache.Store(pat, re)
	return re
}

func tokenize(s string) []string {
	return strings.FieldsFunc(strings.ToLower(s), func(r rune) bool {
		return !unicode.IsLetter(r) && !unicode.IsNumber(r) && r != '_'
	})
}

func buildTermIndex(chunks []Chunk) map[string]map[int]float64 {
	idx := make(map[string]map[int]float64)
	for i, c := range chunks {
		// symbol name weighted 3x, path 2x, content 1x
		for _, t := range tokenize(strings.ToLower(c.Symbol)) {
			addTerm(idx, t, i, 3.0)
		}
		for _, t := range tokenize(strings.ToLower(strings.ReplaceAll(c.Path, "/", " "))) {
			addTerm(idx, t, i, 2.0)
		}
		for _, t := range tokenize(strings.ToLower(c.Content)) {
			addTerm(idx, t, i, 1.0)
		}
	}
	return idx
}

func addTerm(idx map[string]map[int]float64, term string, chunkIdx int, w float64) {
	m, ok := idx[term]
	if !ok {
		m = map[int]float64{}
		idx[term] = m
	}
	m[chunkIdx] += w
}
