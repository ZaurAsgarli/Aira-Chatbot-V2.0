# -*- coding: utf-8 -*-
"""Verification script for all 4 architecture refinements."""

results = []

# --- Check system_prompts.py ---
with open("src/prompts/system_prompts.py", "r", encoding="utf-8") as f:
    prompts = f.read()

prompt_checks = [
    ("QAYDA 1", "NO GEOGRAPHY rule"),
    ("QAYDA 2", "HYBRID VERDICT rule"),
    ("QAYDA 3", "COMPLEXITY SCALING rule"),
    ("QAYDA 4", "HYBRID AWARENESS rule"),
    ("extracted_traits", "extracted_traits context reference in prompt"),
    ("HYBRID VERDICT RULE", "Hybrid verdict in Recommendation section"),
]
for key, label in prompt_checks:
    ok = key in prompts
    results.append((ok, f"system_prompts.py | {label}"))

# --- Check llm_service.py ---
with open("src/services/llm_service.py", "r", encoding="utf-8") as f:
    router = f.read()

router_checks = [
    ("YADDA", "Memory scan instruction in router"),
    ("extracted_traits", "extracted_traits in router JSON schema"),
    ("data.setdefault(\"extracted_traits\"", "extracted_traits normalization in router"),
]
for key, label in router_checks:
    ok = key in router
    results.append((ok, f"llm_service.py | {label}"))

# --- Check web_search_service.py ---
with open("src/services/web_search_service.py", "r", encoding="utf-8") as f:
    web = f.read()

web_checks = [
    ("_is_local_context", "Local context auto-detection"),
    ("_scrape_url", "Page scraping function"),
    ("scraped_content", "scraped_content key on results"),
    ("force_scrape", "force_scrape parameter"),
    ("_enrich_with_scrape", "Enrich method"),
    ("search_market_data", "Market data helper method"),
]
for key, label in web_checks:
    ok = key in web
    results.append((ok, f"web_search_service.py | {label}"))

# --- Check ai_orchestrator.py ---
with open("src/services/ai_orchestrator.py", "r", encoding="utf-8") as f:
    orch = f.read()

orch_checks = [
    ("extracted_traits", "extracted_traits propagation"),
    ("_is_local_msg", "Local-context gate"),
    ("scraped_content", "Scraped content enrichment"),
    ("traits_block", "traits_block in system prompt"),
    ("source_signal", "source_signal hybrid awareness"),
    ("prev_traits", "Trait accumulation across turns"),
    ("force_scrape=_is_local_msg", "force_scrape passed to search"),
]
for key, label in orch_checks:
    ok = key in orch
    results.append((ok, f"ai_orchestrator.py | {label}"))

# --- Print summary ---
print("\n=== ARCHITECTURE REFINEMENT VERIFICATION ===\n")
all_ok = True
for ok, label in results:
    status = "OK" if ok else "MISSING"
    icon = "[+]" if ok else "[X]"
    print(f"  {icon} {status:8s}  {label}")
    if not ok:
        all_ok = False

print()
if all_ok:
    print("ALL CHECKS PASSED - Architecture refinements fully applied.")
else:
    print("SOME CHECKS FAILED - Review missing items above.")
