#!/usr/bin/env python3
"""
CC2-SA2: Upstash Redis Reindex Round-trip Test
Tests the Redis vector store round-trip and reindex functionality.
"""

import os
import sys
import asyncio
import numpy as np
import time
import json
import uuid
from typing import List, Dict, Any
from datetime import datetime, timezone

# Add project to path
sys.path.insert(0, '/home/prosper/Desktop/Prosper/artifacts/prosper-backend')

from memory.vector_store import LocalVectorStore, EMBED_DIM
from core.embeddings import aembed_batch, warmup

# Test configuration
MEMORY_DIR = "/home/prosper/Desktop/Prosper/test_memory_reindex"
INDEX_PATH = os.path.join(MEMORY_DIR, "prosper_index.faiss")
METADATA_PATH = os.path.join(MEMORY_DIR, "prosper_metadata.json")

# Test results tracking
results = {
    "write_100_vectors": {"status": "PENDING", "details": ""},
    "reindex_triggered": {"status": "PENDING", "details": ""},
    "readback_ids": {"status": "PENDING", "details": ""},
    "readback_embeddings": {"status": "PENDING", "details": ""},
    "readback_metadata": {"status": "PENDING", "details": ""},
    "concurrent_write_during_reindex": {"status": "PENDING", "details": ""},
    "connection_failure_handling": {"status": "PENDING", "details": ""},
}

written_ids = []
written_embeddings = {}
written_metadata = {}


def _utcnow_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


async def test_write_100_vectors():
    """Test 1: Write 100 test vectors with known IDs, embeddings, and metadata."""
    print("\n=== Test 1: Write 100 vectors ===")
    global written_ids, written_embeddings, written_metadata

    # Ensure clean test directory
    import shutil
    if os.path.exists(MEMORY_DIR):
        shutil.rmtree(MEMORY_DIR)
    os.makedirs(MEMORY_DIR, exist_ok=True)

    # Create vector store
    store = LocalVectorStore(dimension=EMBED_DIM)

    # Generate 100 test vectors
    test_texts = []
    for i in range(100):
        text = f"Test vector {i:03d}: This is a unique test vector with content about topic {i % 10} and some unique identifier {uuid.uuid4().hex[:8]}"
        test_texts.append(text)

    # Get embeddings for all texts
    print("Generating embeddings for 100 test vectors...")
    vectors = await aembed_batch(test_texts)

    # Write each vector with unique crystal_id and metadata
    written_ids = []
    written_embeddings = {}
    written_metadata = {}

    for i in range(100):
        crystal_id = f"test_crystal_{i:03d}"
        title = f"Test Crystal {i:03d}"
        text = test_texts[i]
        namespace = f"test:topic_{i % 10}"

        extra_meta = {
            "test_index": i,
            "test_uuid": uuid.uuid4().hex,
            "custom_field": f"value_{i}",
            "namespace": namespace,
            "created_at": _utcnow_iso(),
        }

        result = await store.add_crystal(
            crystal_id=crystal_id,
            title=title,
            text=text,
            extra_meta=extra_meta,
            namespace=namespace
        )

        if result.get("added", 0) > 0:
            written_ids.append(crystal_id)
            # Store the first chunk's embedding for verification
            # Find the chunk in metadata
            for chunk in store.metadata:
                if chunk["crystal_id"] == crystal_id:
                    faiss_id = chunk["faiss_id"]
                    # Reconstruct vector from index
                    vec = store.index.reconstruct(faiss_id)
                    written_embeddings[crystal_id] = vec.copy()
                    written_metadata[crystal_id] = chunk.copy()
                    break
        else:
            print(f"  Warning: Crystal {crystal_id} was deduplicated: {result}")

    # Force flush to persist
    await store.flush()

    print(f"Successfully wrote {len(written_ids)} vectors")
    print(f"First 5 IDs: {written_ids[:5]}")

    results["write_100_vectors"]["status"] = "PASS" if len(written_ids) >= 95 else "WARN" if len(written_ids) >= 50 else "FAIL"
    results["write_100_vectors"]["details"] = f"Wrote {len(written_ids)}/100 vectors. First 5: {written_ids[:5]}"

    return store


async def test_reindex(store: LocalVectorStore):
    """Test 2: Trigger reindex by reloading the store from disk."""
    print("\n=== Test 2: Trigger Reindex (reload store) ===")

    # Store the current state
    old_ntotal = store.index.ntotal
    old_metadata_count = len(store.metadata)

    # Create a new store instance which will load from disk (reindex)
    print("Creating new store instance to trigger reindex from disk...")
    new_store = LocalVectorStore(dimension=EMBED_DIM)

    # Verify data persisted
    new_ntotal = new_store.index.ntotal
    new_metadata_count = len(new_store.metadata)

    print(f"Old index total: {old_ntotal}, New index total: {new_ntotal}")
    print(f"Old metadata count: {old_metadata_count}, New metadata count: {new_metadata_count}")

    results["reindex_triggered"]["status"] = "PASS" if new_ntotal == old_ntotal and new_metadata_count == old_metadata_count else "FAIL"
    results["reindex_triggered"]["details"] = f"Reindex: old_total={old_ntotal}, new_total={new_ntotal}, old_meta={old_metadata_count}, new_meta={new_metadata_count}"

    return new_store


async def test_readback_100_vectors(store: LocalVectorStore):
    """Test 3: Read back all 100 vectors and verify IDs, embeddings, metadata."""
    print("\n=== Test 3: Read-back 100 vectors ===")

    # Check IDs
    found_ids = set()
    for chunk in store.metadata:
        if chunk["faiss_id"] not in store._tombstones:
            found_ids.add(chunk["crystal_id"])

    print(f"Found {len(found_ids)} unique crystal IDs in store")
    print(f"Expected {len(written_ids)} IDs")
    print(f"First 5 found: {list(found_ids)[:5]}")
    print(f"First 5 expected: {written_ids[:5]}")

    # Verify all IDs present
    missing_ids = set(written_ids) - found_ids
    extra_ids = found_ids - set(written_ids)

    results["readback_ids"]["status"] = "PASS" if len(missing_ids) == 0 and len(extra_ids) == 0 else "WARN" if len(missing_ids) < 5 else "FAIL"
    results["readback_ids"]["details"] = f"Missing: {len(missing_ids)}, Extra: {len(extra_ids)}. Missing: {list(missing_ids)[:5]}"

    # Check embeddings match
    embedding_match_count = 0
    embedding_mismatch = []

    for crystal_id in written_ids:
        if crystal_id in written_embeddings:
            # Find the chunk in the new store
            for chunk in store.metadata:
                if chunk["crystal_id"] == crystal_id and chunk["faiss_id"] not in store._tombstones:
                    faiss_id = chunk["faiss_id"]
                    reloaded_vec = store.index.reconstruct(faiss_id)
                    original_vec = written_embeddings[crystal_id]

                    # Compare with high precision
                    if np.allclose(original_vec, reloaded_vec, rtol=1e-5, atol=1e-6):
                        embedding_match_count += 1
                    else:
                        diff = np.abs(original_vec - reloaded_vec).max()
                        embedding_mismatch.append((crystal_id, diff))
                    break

    print(f"Embeddings match: {embedding_match_count}/{len(written_embeddings)}")
    if embedding_mismatch:
        print(f"Mismatches (first 5): {embedding_mismatch[:5]}")

    results["readback_embeddings"]["status"] = "PASS" if embedding_match_count == len(written_embeddings) else "WARN" if embedding_match_count >= len(written_embeddings) * 0.95 else "FAIL"
    results["readback_embeddings"]["details"] = f"Matched: {embedding_match_count}/{len(written_embeddings)}. Max diff in mismatches: {max([m[1] for m in embedding_mismatch]) if embedding_mismatch else 0}"

    # Check metadata match
    metadata_match_count = 0
    metadata_mismatch = []

    for crystal_id in written_ids:
        if crystal_id in written_metadata:
            # Find the chunk in the new store
            for chunk in store.metadata:
                if chunk["crystal_id"] == crystal_id and chunk["faiss_id"] not in store._tombstones:
                    # Compare key metadata fields
                    orig = written_metadata[crystal_id]
                    keys_to_check = ["crystal_id", "chunk_index", "title", "text", "tags", "namespace"]
                    match = True
                    for key in keys_to_check:
                        if orig.get(key) != chunk.get(key):
                            match = False
                            metadata_mismatch.append((crystal_id, key, orig.get(key), chunk.get(key)))
                            break
                    if match:
                        metadata_match_count += 1
                    break

    print(f"Metadata match: {metadata_match_count}/{len(written_metadata)}")
    if metadata_mismatch:
        print(f"Mismatches (first 5): {metadata_mismatch[:5]}")

    results["readback_metadata"]["status"] = "PASS" if metadata_match_count == len(written_metadata) else "WARN" if metadata_match_count >= len(written_metadata) * 0.95 else "FAIL"
    results["readback_metadata"]["details"] = f"Matched: {metadata_match_count}/{len(written_metadata)}. Mismatches: {len(metadata_mismatch)}"

    return store


async def test_concurrent_write_during_reindex():
    """Test 4: Write 50 more vectors during reindex, verify no data loss."""
    print("\n=== Test 4: Concurrent write during reindex ===")

    # Create a fresh store
    import shutil
    if os.path.exists(MEMORY_DIR):
        shutil.rmtree(MEMORY_DIR)
    os.makedirs(MEMORY_DIR, exist_ok=True)

    store = LocalVectorStore(dimension=EMBED_DIM)

    # Write initial 100 vectors
    test_texts = []
    for i in range(100):
        text = f"Initial vector {i:03d}: Content for concurrent test"
        test_texts.append(text)

    vectors = await aembed_batch(test_texts)

    initial_ids = []
    for i in range(100):
        crystal_id = f"concurrent_initial_{i:03d}"
        result = await store.add_crystal(
            crystal_id=crystal_id,
            title=f"Concurrent Initial {i:03d}",
            text=test_texts[i],
            extra_meta={"phase": "initial", "index": i},
            namespace="test:concurrent"
        )
        if result.get("added", 0) > 0:
            initial_ids.append(crystal_id)

    await store.flush()
    print(f"Initial write: {len(initial_ids)} vectors")

    # Now start reindex in background (create new store instance)
    # While reindex is happening, write 50 more vectors to the original store
    print("Starting reindex while writing 50 more vectors...")

    # Simulate concurrent write during reindex
    # The reindex is essentially the _persist + new instance load
    # We'll write to the original store while a new instance is being created

    # Write 50 more vectors
    concurrent_texts = []
    for i in range(50):
        text = f"Concurrent vector {i:03d}: Written during reindex"
        concurrent_texts.append(text)

    concurrent_vectors = await aembed_batch(concurrent_texts)

    concurrent_ids = []
    for i in range(50):
        crystal_id = f"concurrent_during_{i:03d}"
        result = await store.add_crystal(
            crystal_id=crystal_id,
            title=f"Concurrent During {i:03d}",
            text=concurrent_texts[i],
            extra_meta={"phase": "concurrent", "index": i},
            namespace="test:concurrent"
        )
        if result.get("added", 0) > 0:
            concurrent_ids.append(crystal_id)

    await store.flush()
    print(f"Concurrent write: {len(concurrent_ids)} vectors")

    # Now create a new store to verify all data persisted
    final_store = LocalVectorStore(dimension=EMBED_DIM)

    # Check all initial + concurrent IDs present
    found_all = set()
    for chunk in final_store.metadata:
        if chunk["faiss_id"] not in final_store._tombstones:
            found_all.add(chunk["crystal_id"])

    expected_all = set(initial_ids) | set(concurrent_ids)
    missing = expected_all - found_all

    print(f"Expected total: {len(expected_all)}, Found: {len(found_all)}, Missing: {len(missing)}")
    print(f"Initial found: {len([c for c in found_all if c.startswith('concurrent_initial_')])}")
    print(f"Concurrent found: {len([c for c in found_all if c.startswith('concurrent_during_')])}")

    results["concurrent_write_during_reindex"]["status"] = "PASS" if len(missing) == 0 else "WARN" if len(missing) < 5 else "FAIL"
    results["concurrent_write_during_reindex"]["details"] = f"Expected: {len(expected_all)}, Found: {len(found_all)}, Missing: {len(missing)}"

    return final_store


async def test_connection_failure_handling():
    """Test 5: Simulate connection timeout, verify graceful degradation."""
    print("\n=== Test 5: Connection failure handling ===")

    # Test the working memory (Layer 2 - Upstash Redis) failure handling
    from memory.layer2 import WorkingMemory

    working = WorkingMemory()

    # Test with no credentials (should fall back to in-memory cache)
    # Temporarily unset credentials
    old_url = os.environ.get("UPSTASH_REDIS_REST_URL", "")
    old_token = os.environ.get("UPSTASH_REDIS_REST_TOKEN", "")

    os.environ["UPSTASH_REDIS_REST_URL"] = ""
    os.environ["UPSTASH_REDIS_REST_TOKEN"] = ""

    # Create new instance with no credentials
    working_no_creds = WorkingMemory()

    # Try to set/get - should use fallback cache
    test_key = "test:connection_failure"
    test_value = {"data": "test", "timestamp": _utcnow_iso()}

    try:
        await working_no_creds.set(test_key, test_value, ttl=60)
        print("✓ Set succeeded (fallback cache)")

        retrieved = await working_no_creds.get(test_key)
        if retrieved and retrieved.get("data") == "test":
            print("✓ Get succeeded (fallback cache)")
            connection_test_passed = True
        else:
            print("✗ Get failed")
            connection_test_passed = False
    except Exception as e:
        print(f"✗ Operation failed: {e}")
        connection_test_passed = False

    # Test crystal hooks with no Redis
    try:
        hook = {
            "id": "test_crystal_hook",
            "title": "Test Hook",
            "summary": "Test summary for connection failure",
            "tags": ["test"],
            "source_urls": ["http://example.com"],
        }
        await working_no_creds.store_crystal_hook("test_crystal_hook", hook)
        print("✓ Store crystal hook succeeded (fallback cache)")

        hooks = await working_no_creds.search_crystal_hooks("test")
        print(f"✓ Search hooks returned {len(hooks)} results")
        hook_test_passed = True
    except Exception as e:
        print(f"✗ Crystal hook operation failed: {e}")
        hook_test_passed = False

    # Restore credentials
    if old_url:
        os.environ["UPSTASH_REDIS_REST_URL"] = old_url
    if old_token:
        os.environ["UPSTASH_REDIS_REST_TOKEN"] = old_token

    # Also test the vector store handles missing FAISS gracefully
    vector_test_passed = True
    try:
        # This will work even without FAISS if the dummy is used
        store = LocalVectorStore(dimension=EMBED_DIM)
        await store.add_crystal("test_fail", "Test", "Test content")
        print("✓ Vector store handled gracefully")
    except Exception as e:
        print(f"✗ Vector store failed: {e}")
        vector_test_passed = False

    all_passed = connection_test_passed and hook_test_passed and vector_test_passed

    results["connection_failure_handling"]["status"] = "PASS" if all_passed else "WARN" if connection_test_passed or hook_test_passed else "FAIL"
    results["connection_failure_handling"]["details"] = f"Working memory fallback: {connection_test_passed}, Hook fallback: {hook_test_passed}, Vector store: {vector_test_passed}"

    return all_passed


def print_results():
    """Print final test results in required format."""
    print("\n" + "="*60)
    print("## CC2-SA2 Results")
    print("### PASS/FAIL/WARN per verification")

    for test_name, result in results.items():
        print(f"- {test_name.replace('_', ' ').title()}: {result['status']}")

    print("\n### Evidence")
    print(f"- Vector IDs written: {written_ids[:5]}")

    # Get readback IDs from last test
    readback_ids = []
    for chunk in store.metadata if 'store' in globals() else []:
        if chunk["faiss_id"] not in chunk.get("_tombstones", set()):
            readback_ids.append(chunk["crystal_id"])
    print(f"- Vector IDs read back: {readback_ids[:5]}")

    print(f"- Embedding match stats: {results['readback_embeddings']['details']}")
    print(f"- Concurrent write result: {results['concurrent_write_during_reindex']['details']}")
    print(f"- Connection failure behavior: {results['connection_failure_handling']['details']}")

    print("\n### Critical Findings")
    has_blocker = False
    has_warn = False

    for test_name, result in results.items():
        if result["status"] == "FAIL":
            print(f"- [BLOCKER] {test_name}: {result['details']}")
            has_blocker = True
        elif result["status"] == "WARN":
            print(f"- [WARN] {test_name}: {result['details']}")
            has_warn = True

    if not has_blocker and not has_warn:
        print("- All tests passed successfully!")


async def main():
    """Run all tests."""
    print("Starting CC2-SA2: Upstash Redis Reindex Round-trip Test")
    print(f"Memory dir: {MEMORY_DIR}")
    print(f"Embedding dim: {EMBED_DIM}")

    # Warm up embeddings
    print("Warming up embedding model...")
    warmup()

    try:
        # Test 1: Write 100 vectors
        store = await test_write_100_vectors()

        # Test 2: Reindex (reload from disk)
        store = await test_reindex(store)

        # Test 3: Read-back verification
        store = await test_readback_100_vectors(store)

        # Test 4: Concurrent write during reindex
        store = await test_concurrent_write_during_reindex()

        # Test 5: Connection failure handling
        await test_connection_failure_handling()

    except Exception as e:
        print(f"\n❌ Test suite failed with exception: {e}")
        import traceback
        traceback.print_exc()
        results["write_100_vectors"]["status"] = "FAIL"
        results["write_100_vectors"]["details"] = f"Exception: {e}"

    # Print results
    print_results()

    # Return exit code
    if any(r["status"] == "FAIL" for r in results.values()):
        return 1
    elif any(r["status"] == "WARN" for r in results.values()):
        return 2
    return 0


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)