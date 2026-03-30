# -*- coding: utf-8 -*-
"""Patch script: injects extracted_traits into the Node 1 router system prompt."""

import re

FILE = "src/services/llm_service.py"

with open(FILE, "r", encoding="utf-8") as f:
    content = f.read()

# Normalize to LF for consistent matching
content_lf = content.replace("\r\n", "\n")

# ---- Locate the router system_prompt block ----
# Find the string between 'system_prompt = """' and the closing '"""'
# We replace the old JSON schema section (without extracted_traits) with the
# new one that includes the YADDAŞ KONTEKST rule and the updated JSON schema.

OLD_SECTION = '''- target_state bu enum-lardan biri olmalıdır: STATE_1 | STATE_2 | STATE_3

JSON sxemi (tam sahələr):
{
  "detected_intent": "greeting" | "academic_admission" | "career_advice" | "out_of_scope",
  "extracted_data": {
    "score": int | null,
    "group": int | null,
    "interest_or_subject": string | null,
    "city_preference": string | null
  },
  "missing_requirements": [],
  "target_state": "STATE_1" | "STATE_2" | "STATE_3",
  "reasoning_for_questions": "qisa: niye bu suallari vermeliyik",
  "tool_triggers": {
    "requires_web_search": boolean,
    "web_search_query": string | null,
    "requires_rag": boolean
  }
}
"""'''

NEW_SECTION = '''- target_state bu enum-lardan biri olmalıdır: STATE_1 | STATE_2 | STATE_3

YADDAŞ KONTEKST SKAN QAYDASI (extracted_traits):
Söhbət tarixçəsini (conversation_history) skan et. Əgər istifadəçi ÖNCƏKİ dövrlərdə
aşağıdakılardan hər hansını açıq qeyd etmişsə:
  - Bir ehtiras/hobbi ilə (məs: "riyaziyyatı sevirəm", "rəsm çəkirəm", "musiqi ilə məşğulam")
  - Konkret bir məhdudiyyətlə (məs: "Gəncədə qalmaq istəyirəm", "ailem xaricə göndərməz")
  - Konkret bir texniki tercihilə (məs: "Python-u sevirəm", "mobil app düzəltmək istəyirəm")
  - Xarakter/persona (məs: "tək işləməyi sevirəm", "komandada dəfələrlə işləmişəm")
Bunları extracted_traits massivində qısa şəkildə qeyd et.
Nümunə: ["loves digital art", "wants to stay in Ganja", "prefers Python"]

JSON sxemi (tam sahələr):
{
  "detected_intent": "greeting" | "academic_admission" | "career_advice" | "out_of_scope",
  "extracted_data": {
    "score": int | null,
    "group": int | null,
    "interest_or_subject": string | null,
    "city_preference": string | null
  },
  "extracted_traits": ["string"],
  "missing_requirements": [],
  "target_state": "STATE_1" | "STATE_2" | "STATE_3",
  "reasoning_for_questions": "qisa: niye bu suallari vermeliyik",
  "tool_triggers": {
    "requires_web_search": boolean,
    "web_search_query": string | null,
    "requires_rag": boolean
  }
}
"""'''

if OLD_SECTION in content_lf:
    new_content = content_lf.replace(OLD_SECTION, NEW_SECTION, 1)
    with open(FILE, "w", encoding="utf-8", newline="\n") as f:
        f.write(new_content)
    print("SUCCESS: extracted_traits added to router prompt.")
else:
    print("ERROR: Old section not found – check line endings or encoding.")
    # Find closest match hint
    idx = content_lf.find("target_state bu enum-lardan")
    if idx >= 0:
        print(f"Hint: found partial match at index {idx}")
        print(repr(content_lf[idx : idx + 200]))
