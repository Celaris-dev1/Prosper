# Prosper Debug Plan

## Overview
This document outlines the staged checkpoints, test inputs, and pass/fail criteria for debugging the Prosper system.

## Checkpoints

### Infrastructure Tier
Scope: artifacts/prosper-backend/core/llm.py, artifacts/prosper-backend/core/llm_provider.py, artifacts/prosper-backend/core/cost_router.py, the job queue, Redis/REDIS_DISABLED behavior, artifacts/prosper-backend/core/sandbox.py, artifacts/prosper-backend/core/hallucination_guard.py, artifacts/prosper-backend/core/api_keys_manager.py. Pure-Python, no heavy install needed — verify fully, don't defer any of this tier.

1. **LLM Provider Chain**
   - **Test Input**: Send a real call through the LLM provider chain.
   - **Pass/Fail Criteria**: Confirm which provider actually serves the call.
   - **Expected Result**: The call should be served by the primary provider.

2. **Fallback Mechanism**
   - **Test Input**: Force a failure on the primary provider (bad key/unreachable endpoint).
   - **Pass/Fail Criteria**: Confirm fallback genuinely engages and report the real provider that served the retry.
   - **Expected Result**: The fallback provider should serve the retry.

3. **REDIS_DISABLED Behavior**
   - **Test Input**: Run the app with REDIS_DISABLED.
   - **Pass/Fail Criteria**: Confirm the app runs cleanly without Redis present, not silently retry/timeout.
   - **Expected Result**: The app should run without issues.

4. **Sandbox Isolation**
   - **Test Input**: Run sandbox.py.
   - **Pass/Fail Criteria**: Confirm bubblewrap isolation actually engages, not just the subprocess fallback.
   - **Expected Result**: Bubblewrap isolation should engage.

5. **Hallucination Guard**
   - **Test Input**: Run hallucination_guard.py against content with a known factual error.
   - **Pass/Fail Criteria**: Confirm it flags the error.
   - **Expected Result**: The error should be flagged.

6. **API Keys Manager**
   - **Test Input**: Use api_keys_manager.py to store, retrieve, and use a key end to end.
   - **Pass/Fail Criteria**: Confirm the key is stored, retrieved, and used correctly.
   - **Expected Result**: The key should be managed correctly.

### Memory System Tier
1. **Memory Sequence**
   - **Test Input**: Write a memory, retrieve and confirm it matches, write a contradicting memory.
   - **Pass/Fail Criteria**: Confirm contradiction_resolver.py detects/handles the contradiction.
   - **Expected Result**: The contradiction should be detected and handled.

2. **Decay Cron**
   - **Test Input**: Run decay_cron.py on a fast-forwarded timestamp.
   - **Pass/Fail Criteria**: Confirm it actually prunes/decays something.
   - **Expected Result**: The cron should prune/decay as expected.

3. **Temporal Ranker and Scorer**
   - **Test Input**: Spot-check temporal_ranker.py and scorer.py with a real retrieval query.
   - **Pass/Fail Criteria**: Confirm they work as expected.
   - **Expected Result**: The ranker and scorer should work correctly.

### Orchestration Tier
1. **Non-Game Spec**
   - **Test Input**: Run a simple non-game spec through each system's real entry point.
   - **Pass/Fail Criteria**: Confirm each produces real files on disk, not just a job ID.
   - **Expected Result**: Real files should be produced.

2. **Generalization**
   - **Test Input**: Report on whether "generalizes beyond games" holds in practice.
   - **Pass/Fail Criteria**: Determine which system works best and whether the others are redundant/legacy.
   - **Expected Result**: The report should be accurate.

### Reliability Tier
1. **Deadlock Detector**
   - **Test Input**: Create a real circular wait.
   - **Pass/Fail Criteria**: Confirm it detects and resolves the cycle rather than hanging.
   - **Expected Result**: The cycle should be detected and resolved.

2. **Distributed Lock**
   - **Test Input**: Simulate two competing lock requests.
   - **Pass/Fail Criteria**: Confirm a conflict is actually prevented.
   - **Expected Result**: The conflict should be prevented.

3. **Fault Isolator**
   - **Test Input**: Simulate one worker stage failing mid-job.
   - **Pass/Fail Criteria**: Confirm isolation and correct merging of successful stages.
   - **Expected Result**: The stages should be isolated and merged correctly.

4. **Graceful Degradation**
   - **Test Input**: Force the primary path to fail.
   - **Pass/Fail Criteria**: Confirm the fallback cache/model chain engages and health_check reports correctly.
   - **Expected Result**: The fallback should engage and health_check should report correctly.

### Payments/License + Routes Sweep + Handoff
1. **Stripe Webhook**
   - **Test Input**: Mock a realistic payload for routes/payments.py's Stripe webhook.
   - **Pass/Fail Criteria**: Confirm what the webhook does on a successful payment and whether license enforcement is connected to payment.
   - **Expected Result**: The webhook should work as expected and license enforcement should be connected.

2. **Routes Sweep**
   - **Test Input**: Confirm each untouched route imports cleanly and hit each endpoint with a minimal real request.
   - **Pass/Fail Criteria**: Confirm it returns something other than an unhandled 500.
   - **Expected Result**: The routes should work as expected.

3. **Handoff**
   - **Test Input**: Produce DEFERRED_ITEMS.md.
   - **Pass/Fail Criteria**: List every deferred item with enough detail for a session on the AMD Developer Cloud instance.
   - **Expected Result**: The DEFERRED_ITEMS.md should be comprehensive.