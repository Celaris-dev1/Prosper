# CC0-V2 Live Check — 2026-08-03T14:45:00Z

- [PASS] Grep audit: `grep -rn "\.state\s*="` across conductor/ and routes/ returns zero direct assignments outside `state_machine.py` and `models.py` (read operations `==` excluded)
- [PASS] Illegal transition raises: `transition(unit, UnitState.APPROVED)` from PENDING raises `ValueError: Illegal transition`
- [PASS] APPROVED without record raises: `transition(unit, UnitState.APPROVED, record=None)` from AWAITING_REVIEW raises `ValueError: Cannot APPROVE unit test_unit without a VerificationRecord`
- [PASS] APPROVED with failing tier raises: L1 PASS + L2 FAIL record at tier 1 raises `ValueError: does not meet required verification levels for tier 1`
- [PASS] Cache hit reuses record: `get_or_compute_record()` returns cached `VerificationRecord` without calling compute function (verified with `compute_called` flag)
- [PASS] Evidence integrity: Real unit with real `input_hash` has cached record on disk at `data/verification/{unit_id}/{input_hash}.json`; second request returns same timestamp record

## Evidence
- Grep audit: 0 violations in conductor/ and routes/
- State machine: All 3 illegal transition tests raise correct ValueError messages
- Cache: `get_or_compute_record()` with real `input_hash` (sha256 of unit files) correctly returns cached record without calling compute_fn

## Next Steps
1. Find a real unit that reached APPROVED in live DB and verify it has VerificationRecord attached
2. Monitor cache hit rate in production
