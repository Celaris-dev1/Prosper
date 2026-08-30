package router

import (
	"sync"
)

// Budget tracks spend per key (user/project) with circuit breakers.
type Budget struct {
	mu     sync.Mutex
	spend  map[string]float64
	caps   map[string]float64
	warned map[string]bool
}

func NewBudget() *Budget {
	return &Budget{
		spend:  map[string]float64{},
		caps:   map[string]float64{},
		warned: map[string]bool{},
	}
}

func (b *Budget) SetCap(key string, capUSD float64) {
	b.mu.Lock()
	defer b.mu.Unlock()
	b.caps[key] = capUSD
}

// Record adds spend; returns (warn, halt).
func (b *Budget) Record(key string, usd float64) (bool, bool) {
	b.mu.Lock()
	defer b.mu.Unlock()
	b.spend[key] += usd
	cap, hasCap := b.caps[key]
	if !hasCap || cap <= 0 {
		return false, false
	}
	ratio := b.spend[key] / cap
	if ratio >= 1.0 {
		return true, true
	}
	if ratio >= 0.8 {
		b.warned[key] = true
		return true, false
	}
	return false, false
}

func (b *Budget) Spend(key string) float64 {
	b.mu.Lock()
	defer b.mu.Unlock()
	return b.spend[key]
}

func (b *Budget) Cap(key string) float64 {
	b.mu.Lock()
	defer b.mu.Unlock()
	return b.caps[key]
}
