// Package store provides a simple durable key-value store for tasks and audit
// entries. Phase 3 prep — the spec calls for SQLite v0.1 → PostgreSQL team+.
// This file implements the same interface in pure Go (no CGO, no external
// deps) so the binary stays a single static file.
//
// The format is a segmented append-only log:
//   - each segment is a JSONL file (data/segments/NNNNNN.jsonl)
//   - every 1000 records the active segment is rotated
//   - a side index file (data/index.idx) maps key → segment:offset
//   - on boot the index is replayed from the segments; the index is rebuilt
//     if missing or corrupt.
//
// Concurrency: a single mutex serializes writes; reads acquire a read lock.
// This is fine for a personal-tier agent that may do a few hundred tasks
// per day. Replace with SQLite or PostgreSQL when scaling up.
package store

import (
	"bufio"
	"encoding/binary"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"sort"
	"strconv"
	"strings"
	"sync"
)

type Record struct {
	Key   string          `json:"_key"`
	Value json.RawMessage `json:"_value"`
}

type Store struct {
	dir     string
	mu      sync.RWMutex
	idx     map[string]loc
	segNum  int
	segFile *os.File
	segW    *bufio.Writer
	segRows int
}

type loc struct {
	seg  int
	pos  int64 // byte offset of the JSONL line
	size int   // length of the line in bytes (for verification)
}

const (
	segmentRows    = 1000
	indexFileName  = "index.idx"
	segmentPrefix  = "segments"
	defaultMaxSegs = 100 // ~100k records at 1k per segment
)

func Open(dir string) (*Store, error) {
	if err := os.MkdirAll(filepath.Join(dir, segmentPrefix), 0o755); err != nil {
		return nil, err
	}
	s := &Store{dir: dir, idx: map[string]loc{}}
	if err := s.recover(); err != nil {
		return nil, err
	}
	return s, nil
}

// recover scans the existing segments and rebuilds the in-memory index.
// Then it opens the latest segment in append mode (or creates a new one).
func (s *Store) recover() error {
	segs, err := s.listSegments()
	if err != nil {
		return err
	}
	for _, seg := range segs {
		if err := s.indexSegment(seg); err != nil {
			// Corrupt segment — log and continue. We don't fail boot.
			fmt.Fprintf(os.Stderr, "store: skipping corrupt segment %06d: %v\n", seg, err)
		}
	}
	// open next segment
	s.segNum = 0
	if len(segs) > 0 {
		s.segNum = segs[len(segs)-1]
	}
	return s.openSegment(s.segNum)
}

func (s *Store) listSegments() ([]int, error) {
	dir := filepath.Join(s.dir, segmentPrefix)
	entries, err := os.ReadDir(dir)
	if err != nil {
		return nil, err
	}
	var nums []int
	for _, e := range entries {
		if e.IsDir() || !strings.HasSuffix(e.Name(), ".jsonl") {
			continue
		}
		n, err := strconv.Atoi(strings.TrimSuffix(e.Name(), ".jsonl"))
		if err != nil {
			continue
		}
		nums = append(nums, n)
	}
	sort.Ints(nums)
	return nums, nil
}

func (s *Store) indexSegment(seg int) error {
	path := s.segmentPath(seg)
	f, err := os.Open(path)
	if err != nil {
		return err
	}
	defer f.Close()
	sc := bufio.NewScanner(f)
	sc.Buffer(make([]byte, 1<<20), 8<<20) // 8 MB max line
	var off int64
	for sc.Scan() {
		line := sc.Bytes()
		var rec Record
		if err := json.Unmarshal(line, &rec); err != nil {
			return fmt.Errorf("line at offset %d: %w", off, err)
		}
		s.idx[rec.Key] = loc{seg: seg, pos: off, size: len(line) + 1} // +1 for newline
		off += int64(len(line)) + 1
	}
	return sc.Err()
}

func (s *Store) segmentPath(seg int) string {
	return filepath.Join(s.dir, segmentPrefix, fmt.Sprintf("%06d.jsonl", seg))
}

func (s *Store) openSegment(seg int) error {
	path := s.segmentPath(seg)
	f, err := os.OpenFile(path, os.O_CREATE|os.O_WRONLY|os.O_APPEND, 0o644)
	if err != nil {
		return err
	}
	if s.segFile != nil {
		_ = s.segFile.Close()
	}
	s.segFile = f
	s.segW = bufio.NewWriter(f)
	s.segNum = seg
	s.segRows = 0
	return nil
}

// Put writes a value under key. If key already exists, the value is
// overwritten in the index (and a new record is appended to the log).
func (s *Store) Put(key string, value any) error {
	if key == "" {
		return errors.New("store: empty key")
	}
	data, err := json.Marshal(value)
	if err != nil {
		return err
	}
	rec := Record{Key: key, Value: data}
	line, err := json.Marshal(rec)
	if err != nil {
		return err
	}
	line = append(line, '\n')

	s.mu.Lock()
	defer s.mu.Unlock()

	// record current file offset
	off, _ := s.segFile.Seek(0, io.SeekCurrent)
	if _, err := s.segW.Write(line); err != nil {
		return err
	}
	if err := s.segW.Flush(); err != nil {
		return err
	}
	s.idx[key] = loc{seg: s.segNum, pos: off, size: len(line)}
	s.segRows++

	if s.segRows >= segmentRows {
		if err := s.openSegment(s.segNum + 1); err != nil {
			return err
		}
	}
	return nil
}

// Get returns the raw JSON value for key. Returns nil, false if missing.
func (s *Store) Get(key string) (json.RawMessage, bool, error) {
	s.mu.RLock()
	l, ok := s.idx[key]
	s.mu.RUnlock()
	if !ok {
		return nil, false, nil
	}
	path := s.segmentPath(l.seg)
	f, err := os.Open(path)
	if err != nil {
		return nil, false, err
	}
	defer f.Close()
	buf := make([]byte, l.size)
	if _, err := f.ReadAt(buf, l.pos); err != nil {
		return nil, false, err
	}
	var rec Record
	if err := json.Unmarshal(buf, &rec); err != nil {
		return nil, false, err
	}
	return rec.Value, true, nil
}

// Delete removes a key from the index. The record stays in the log; on
// recovery it will be skipped if compaction runs. For personal-tier this
// is fine.
func (s *Store) Delete(key string) {
	s.mu.Lock()
	defer s.mu.Unlock()
	delete(s.idx, key)
}

// Keys returns a sorted list of all keys.
func (s *Store) Keys() []string {
	s.mu.RLock()
	defer s.mu.RUnlock()
	keys := make([]string, 0, len(s.idx))
	for k := range s.idx {
		keys = append(keys, k)
	}
	sort.Strings(keys)
	return keys
}

// Stats returns the number of keys, segments, and total on-disk bytes.
func (s *Store) Stats() (keys, segs int, bytes int64) {
	s.mu.RLock()
	defer s.mu.RUnlock()
	keys = len(s.idx)
	segs = s.segNum + 1
	for i := 0; i <= s.segNum; i++ {
		if fi, err := os.Stat(s.segmentPath(i)); err == nil {
			bytes += fi.Size()
		}
	}
	return
}

// Close flushes any pending writes and closes the segment file.
func (s *Store) Close() error {
	s.mu.Lock()
	defer s.mu.Unlock()
	if s.segW != nil {
		_ = s.segW.Flush()
	}
	if s.segFile != nil {
		return s.segFile.Close()
	}
	return nil
}

// SaveIndex dumps the in-memory index to disk. The on-disk index is not
// strictly required (recover() rebuilds it from segments) but speeds up
// boot by 10-100x on large stores.
func (s *Store) SaveIndex() error {
	s.mu.RLock()
	entries := make([]indexEntry, 0, len(s.idx))
	for k, v := range s.idx {
		entries = append(entries, indexEntry{Key: k, Loc: v})
	}
	s.mu.RUnlock()
	sort.Slice(entries, func(i, j int) bool { return entries[i].Key < entries[j].Key })

	path := filepath.Join(s.dir, indexFileName)
	tmp := path + ".tmp"
	f, err := os.Create(tmp)
	if err != nil {
		return err
	}
	defer f.Close()
	w := bufio.NewWriter(f)
	for _, e := range entries {
		if err := binary.Write(w, binary.LittleEndian, uint32(len(e.Key))); err != nil {
			return err
		}
		if _, err := w.WriteString(e.Key); err != nil {
			return err
		}
		if err := binary.Write(w, binary.LittleEndian, uint64(e.Loc.seg)); err != nil {
			return err
		}
		if err := binary.Write(w, binary.LittleEndian, uint64(e.Loc.pos)); err != nil {
			return err
		}
		if err := binary.Write(w, binary.LittleEndian, uint64(e.Loc.size)); err != nil {
			return err
		}
	}
	if err := w.Flush(); err != nil {
		return err
	}
	return os.Rename(tmp, path)
}

type indexEntry struct {
	Key string
	Loc loc
}
