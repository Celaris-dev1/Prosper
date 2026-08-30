package contextengine

// TermsFor exposes the term index for debugging/tests.
func (e *Engine) TermsFor(term string) map[int]float64 {
	e.mu.RLock()
	defer e.mu.RUnlock()
	return e.terms[term]
}
