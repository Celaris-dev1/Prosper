#!/usr/bin/env bash
#===============================================================================
# test_hermes_tasks.sh — Test all Hermes tasks for Prosper v5.51
#===============================================================================
# Tests:
# 1. H1 - GDD Upload UI (frontend component exists)
# 2. H2 - Memory Library Tab (frontend component exists)
# 3. H3 - Build from Memory UI (frontend component exists)
# 4. H4 - /upload-gdd endpoint (backend endpoint)
# 5. H5 - /memory/gdds endpoint (backend endpoint)
# 6. H6 - LiteLLM Virtual Keys (config file)
# 7. H7 - Startup script updated (health checks)
# 8. H8 - README documentation (updated)
#
# Usage: bash test_hermes_tasks.sh
#===============================================================================

set -e

PROSPER_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
BACKEND_DIR="${PROSPER_ROOT}/artifacts/prosper-backend"
UI_DIR="${BACKEND_DIR}/prosper-ui-src/artifacts/prosper-ui"

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

pass_count=0
fail_count=0

echo "=========================================="
echo "Testing Hermes Tasks for Prosper v5.51"
echo "=========================================="
echo

# Test H1: GDD Upload UI component exists
echo -n "[H1] Checking GDD Upload UI component... "
if [ -f "${UI_DIR}/src/components/GDDUpload.tsx" ]; then
    echo -e "${GREEN}PASS${NC}"
    pass_count=$((pass_count + 1))
else
    echo -e "${RED}FAIL${NC} - GDDUpload.tsx not found"
    fail_count=$((fail_count + 1))
fi

# Test H1: Check for GDDUploadDialog export
echo -n "[H1] Checking GDDUploadDialog export... "
if grep -q "GDDUploadDialog" "${UI_DIR}/src/components/GDDUpload.tsx"; then
    echo -e "${GREEN}PASS${NC}"
    pass_count=$((pass_count + 1))
else
    echo -e "${RED}FAIL${NC} - GDDUploadDialog not found"
    fail_count=$((fail_count + 1))
fi

# Test H2: Memory Library component exists
echo -n "[H2] Checking Memory Library component... "
if [ -f "${UI_DIR}/src/components/GDDUpload.tsx" ]; then
    if grep -q "MemoryLibrary" "${UI_DIR}/src/components/GDDUpload.tsx"; then
        echo -e "${GREEN}PASS${NC}"
        pass_count=$((pass_count + 1))
    else
        echo -e "${RED}FAIL${NC} - MemoryLibrary not found"
        fail_count=$((fail_count + 1))
    fi
else
    echo -e "${RED}FAIL${NC} - GDDUpload.tsx not found"
    fail_count=$((fail_count + 1))
fi

# Test H2: MemoryLibraryPage exists
echo -n "[H2] Checking MemoryLibraryPage... "
if [ -f "${UI_DIR}/src/pages/MemoryLibraryPage.tsx" ]; then
    echo -e "${GREEN}PASS${NC}"
    pass_count=$((pass_count + 1))
else
    echo -e "${RED}FAIL${NC} - MemoryLibraryPage.tsx not found"
    fail_count=$((fail_count + 1))
fi

# Test H3: BuildFromMemorySelector exists
echo -n "[H3] Checking BuildFromMemorySelector... "
if grep -q "BuildFromMemorySelector" "${UI_DIR}/src/components/GDDUpload.tsx"; then
    echo -e "${GREEN}PASS${NC}"
    pass_count=$((pass_count + 1))
else
    echo -e "${RED}FAIL${NC} - BuildFromMemorySelector not found"
    fail_count=$((fail_count + 1))
fi

# Test H3: GDDBadge exists
echo -n "[H3] Checking GDDBadge component... "
if grep -q "GDDBadge" "${UI_DIR}/src/components/GDDUpload.tsx"; then
    echo -e "${GREEN}PASS${NC}"
    pass_count=$((pass_count + 1))
else
    echo -e "${RED}FAIL${NC} - GDDBadge not found"
    fail_count=$((fail_count + 1))
fi

# Test H3: GDD components integrated in GamePage
echo -n "[H3] Checking GamePage integration... "
if grep -q "GDDUploadDialog\|BuildFromMemorySelector" "${UI_DIR}/src/pages/GamePage.tsx"; then
    echo -e "${GREEN}PASS${NC}"
    pass_count=$((pass_count + 1))
else
    echo -e "${RED}FAIL${NC} - GDD components not integrated in GamePage"
    fail_count=$((fail_count + 1))
fi

# Test H3: Memory Library tab added to GamePage
echo -n "[H2] Checking Memory Library tab in GamePage... "
if grep -q "memory-library" "${UI_DIR}/src/pages/GamePage.tsx"; then
    echo -e "${GREEN}PASS${NC}"
    pass_count=$((pass_count + 1))
else
    echo -e "${RED}FAIL${NC} - Memory Library tab not found in GamePage"
    fail_count=$((fail_count + 1))
fi

# Test H4: /upload-gdd endpoint exists
echo -n "[H4] Checking /upload-gdd endpoint... "
if [ -f "${BACKEND_DIR}/routes/gdd_upload.py" ]; then
    if grep -q "upload-gdd" "${BACKEND_DIR}/routes/gdd_upload.py"; then
        echo -e "${GREEN}PASS${NC}"
        pass_count=$((pass_count + 1))
    else
        echo -e "${RED}FAIL${NC} - /upload-gdd endpoint not found"
        fail_count=$((fail_count + 1))
    fi
else
    echo -e "${RED}FAIL${NC} - gdd_upload.py not found"
    fail_count=$((fail_count + 1))
fi

# Test H4: Check for chunking logic
echo -n "[H4] Checking chunking logic (8000 tokens)... "
if grep -q "MAX_CHUNK_TOKENS.*8000\|8000.*MAX_CHUNK_TOKENS" "${BACKEND_DIR}/routes/gdd_upload.py"; then
    echo -e "${GREEN}PASS${NC}"
    pass_count=$((pass_count + 1))
else
    echo -e "${RED}FAIL${NC} - Chunking logic not found"
    fail_count=$((fail_count + 1))
fi

# Test H4: Check for /learn integration
echo -n "[H4] Checking /learn integration... "
if grep -q "send_to_learn\|/learn" "${BACKEND_DIR}/routes/gdd_upload.py"; then
    echo -e "${GREEN}PASS${NC}"
    pass_count=$((pass_count + 1))
else
    echo -e "${RED}FAIL${NC} - /learn integration not found"
    fail_count=$((fail_count + 1))
fi

# Test H5: /memory/gdds endpoint exists
echo -n "[H5] Checking /memory/gdds endpoint... "
if grep -q "memory/gdds" "${BACKEND_DIR}/routes/gdd_upload.py"; then
    echo -e "${GREEN}PASS${NC}"
    pass_count=$((pass_count + 1))
else
    echo -e "${RED}FAIL${NC} - /memory/gdds endpoint not found"
    fail_count=$((fail_count + 1))
fi

# Test H5: Check for list and detail endpoints
echo -n "[H5] Checking list and detail endpoints... "
if grep -q "list_gdds\|get_gdd_chunks" "${BACKEND_DIR}/routes/gdd_upload.py"; then
    echo -e "${GREEN}PASS${NC}"
    pass_count=$((pass_count + 1))
else
    echo -e "${RED}FAIL${NC} - List/detail endpoints not found"
    fail_count=$((fail_count + 1))
fi

# Test H6: LiteLLM config exists
echo -n "[H6] Checking LiteLLM v5.51 config... "
if [ -f "${PROSPER_ROOT}/litellm_config_v551.yaml" ]; then
    echo -e "${GREEN}PASS${NC}"
    pass_count=$((pass_count + 1))
else
    echo -e "${RED}FAIL${NC} - litellm_config_v551.yaml not found"
    fail_count=$((fail_count + 1))
fi

# Test H6: Check for virtual keys
echo -n "[H6] Checking virtual keys in config... "
if [ -f "${PROSPER_ROOT}/litellm_config_v551.yaml" ]; then
    if grep -q "hermes_key\|cc1_key\|cc2_key" "${PROSPER_ROOT}/litellm_config_v551.yaml"; then
        echo -e "${GREEN}PASS${NC}"
        pass_count=$((pass_count + 1))
    else
        echo -e "${RED}FAIL${NC} - Virtual keys not found in config"
        fail_count=$((fail_count + 1))
    fi
else
    echo -e "${RED}FAIL${NC} - Config file not found"
    fail_count=$((fail_count + 1))
fi

# Test H6: Check for TPM limits
echo -n "[H6] Checking TPM limits in config... "
if [ -f "${PROSPER_ROOT}/litellm_config_v551.yaml" ]; then
    if grep -q "tpm_limit" "${PROSPER_ROOT}/litellm_config_v551.yaml"; then
        echo -e "${GREEN}PASS${NC}"
        pass_count=$((pass_count + 1))
    else
        echo -e "${RED}FAIL${NC} - TPM limits not found in config"
        fail_count=$((fail_count + 1))
    fi
else
    echo -e "${RED}FAIL${NC} - Config file not found"
    fail_count=$((fail_count + 1))
fi

# Test H7: Startup script health checks
echo -n "[H7] Checking startup script health checks... "
if grep -q "/upload-gdd\|/memory/gdds" "${PROSPER_ROOT}/start_prosper_dev.sh"; then
    echo -e "${GREEN}PASS${NC}"
    pass_count=$((pass_count + 1))
else
    echo -e "${RED}FAIL${NC} - Health checks not found in startup script"
    fail_count=$((fail_count + 1))
fi

# Test H8: README documentation
echo -n "[H8] Checking README updates... "
if grep -q "v5.51\|GDD Upload\|Memory Library" "${PROSPER_ROOT}/Prosper.md"; then
    echo -e "${GREEN}PASS${NC}"
    pass_count=$((pass_count + 1))
else
    echo -e "${RED}FAIL${NC} - v5.51 documentation not found in README"
    fail_count=$((fail_count + 1))
fi

# Test H8: Scope ratio table
echo -n "[H8] Checking scope ratio table... "
if grep -q "Scope.*Servers.*Services.*Files\|Celaris" "${PROSPER_ROOT}/Prosper.md"; then
    echo -e "${GREEN}PASS${NC}"
    pass_count=$((pass_count + 1))
else
    echo -e "${RED}FAIL${NC} - Scope ratio table not found in README"
    fail_count=$((fail_count + 1))
fi

# Summary
echo
echo "=========================================="
echo "Hermes Tasks Test Summary"
echo "=========================================="
echo -e "${GREEN}PASS: ${pass_count}${NC}"
echo -e "${RED}FAIL: ${fail_count}${NC}"
echo
echo "Total tests: $((pass_count + fail_count))"
echo "Success rate: $((pass_count * 100 / (pass_count + fail_count)))%"
echo

if [ $fail_count -eq 0 ]; then
    echo -e "${GREEN}✓ All Hermes tasks verified!${NC}"
    exit 0
else
    echo -e "${RED}✗ Some tests failed. Please check the output above.${NC}"
    exit 1
fi
