package store

import (
	"testing"
)

func TestStore_PutGet(t *testing.T) {
	dir := t.TempDir()
	s, err := Open(dir)
	if err != nil {
		t.Fatal(err)
	}
	defer s.Close()
	if err := s.Put("k1", map[string]any{"x": 1, "name": "alice"}); err != nil {
		t.Fatal(err)
	}
	v, ok, err := s.Get("k1")
	if err != nil || !ok {
		t.Fatalf("Get failed: ok=%v err=%v", ok, err)
	}
	if string(v) == "" {
		t.Fatal("empty value")
	}
}

func TestStore_Overwrite(t *testing.T) {
	dir := t.TempDir()
	s, _ := Open(dir)
	defer s.Close()
	s.Put("k", "v1")
	s.Put("k", "v2")
	v, _, _ := s.Get("k")
	if string(v) != `"v2"` {
		t.Errorf("expected v2, got %s", v)
	}
}

func TestStore_Delete(t *testing.T) {
	dir := t.TempDir()
	s, _ := Open(dir)
	defer s.Close()
	s.Put("k", "v")
	s.Delete("k")
	_, ok, _ := s.Get("k")
	if ok {
		t.Error("expected k to be gone")
	}
}

func TestStore_Recovery(t *testing.T) {
	dir := t.TempDir()
	s, _ := Open(dir)
	for i := 0; i < 50; i++ {
		s.Put(keyN(i), i)
	}
	s.Close()
	// re-open
	s2, err := Open(dir)
	if err != nil {
		t.Fatal(err)
	}
	defer s2.Close()
	if len(s2.Keys()) != 50 {
		t.Errorf("expected 50 keys, got %d", len(s2.Keys()))
	}
	for i := 0; i < 50; i++ {
		v, ok, _ := s2.Get(keyN(i))
		if !ok {
			t.Errorf("missing key %d", i)
		}
		_ = v
	}
}

func TestStore_SegmentsRotate(t *testing.T) {
	dir := t.TempDir()
	s, _ := Open(dir)
	defer s.Close()
	// Write more than segmentRows to force rotation.
	for i := 0; i < segmentRows+10; i++ {
		s.Put(keyN(i), i)
	}
	segs, _, _ := s.Stats()
	if segs < 2 {
		t.Errorf("expected ≥2 segments, got %d", segs)
	}
}

func keyN(i int) string { return "k/" + itoa(i) }

func itoa(i int) string {
	if i == 0 {
		return "0"
	}
	var b [20]byte
	pos := len(b)
	for i > 0 {
		pos--
		b[pos] = byte('0' + i%10)
		i /= 10
	}
	return string(b[pos:])
}
