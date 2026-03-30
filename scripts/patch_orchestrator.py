# -*- coding: utf-8 -*-
"""Patch script: orchestrator refinements for extracted_traits and web enrichment."""

FILE = "src/services/ai_orchestrator.py"

with open(FILE, "r", encoding="utf-8") as f:
    content = f.read()

content = content.replace("\r\n", "\n")

# ===========================================================================
# PATCH 1: Extract extracted_traits from node1 + merge across turns
# ===========================================================================
OLD1 = (
    "        target_state = str(node1.get(\"target_state\", \"STATE_2\"))\n"
    "        extracted_data = node1.get(\"extracted_data\", {}) if isinstance(node1.get(\"extracted_data\", {}), dict) else {}\n"
    "        missing_requirements = node1.get(\"missing_requirements\", []) if isinstance(node1.get(\"missing_requirements\", []), list) else []\n"
    "        tool_triggers = node1.get(\"tool_triggers\", {}) if isinstance(node1.get(\"tool_triggers\", {}), dict) else {}\n"
)

NEW1 = (
    "        target_state = str(node1.get(\"target_state\", \"STATE_2\"))\n"
    "        extracted_data = node1.get(\"extracted_data\", {}) if isinstance(node1.get(\"extracted_data\", {}), dict) else {}\n"
    "        missing_requirements = node1.get(\"missing_requirements\", []) if isinstance(node1.get(\"missing_requirements\", []), list) else []\n"
    "        tool_triggers = node1.get(\"tool_triggers\", {}) if isinstance(node1.get(\"tool_triggers\", {}), dict) else {}\n"
    "\n"
    "        # --- MEMORY FIX: extract_traits accumulation ---\n"
    "        new_traits: list[str] = node1.get(\"extracted_traits\", [])\n"
    "        if not isinstance(new_traits, list):\n"
    "            new_traits = []\n"
    "        prev_traits: list[str] = ctx.get(\"extracted_traits\", [])\n"
    "        extracted_traits: list[str] = list(dict.fromkeys(prev_traits + new_traits))\n"
    "        ctx[\"extracted_traits\"] = extracted_traits\n"
)

# ===========================================================================
# PATCH 2: Local-context web gate (replace GUCA tool injection block)
# ===========================================================================
OLD2 = (
    "        # GUCA 3.0 tool injection discipline:\n"
    "        # In STATE 2 we must not inject university matrices/roadmaps/tech-stack.\n"
    "        # So we disable both web search and RAG unless we are actually generating STATE 3.\n"
    "        if target_state != \"STATE_3\":\n"
    "            tool_triggers = {\n"
    "                \"requires_web_search\": False,\n"
    "                \"web_search_query\": None,\n"
    "                \"requires_rag\": False,\n"
    "            }\n"
)

NEW2 = (
    "        # GUCA 3.0 tool injection: no roadmaps/tech-stack in STATE 2, but allow\n"
    "        # a targeted web search when the message is local-context (AZ market/DIM).\n"
    "        _local_kws = [\n"
    "            \"azerbaycan\", \"azerbaycan\", \"dim\",\n"
    "            \"maas\", \"kecid bal\",\n"
    "            \"realliqinda\", \"yerli bazar\",\n"
    "        ]\n"
    "        _local_kws_az = [\n"
    "            \"azərbaycan\", \"azerbaycan\", \"dim\", \"maaş\", \"keçid bal\",\n"
    "            \"reallığında\", \"yerli bazar\", \"gəncə\", \"bakı\", \"sumqayıt\",\n"
    "        ]\n"
    "        _msg_lower = msg.casefold()\n"
    "        _is_local_msg = any(kw in _msg_lower for kw in _local_kws + _local_kws_az)\n"
    "\n"
    "        if target_state != \"STATE_3\":\n"
    "            if _is_local_msg and interest_or_subject:\n"
    "                tool_triggers = {\n"
    "                    \"requires_web_search\": True,\n"
    "                    \"web_search_query\": f\"{interest_or_subject} {msg[:80]} Azərbaycan 2025\",\n"
    "                    \"requires_rag\": False,\n"
    "                }\n"
    "            else:\n"
    "                tool_triggers = {\n"
    "                    \"requires_web_search\": False,\n"
    "                    \"web_search_query\": None,\n"
    "                    \"requires_rag\": False,\n"
    "                }\n"
    "        else:\n"
    "            # For STATE_3 non-local, keep router decision as-is.\n"
    "            pass\n"
)

# ===========================================================================
# PATCH 3: Enrich web_results with scraped_content
# ===========================================================================
OLD3 = (
    "        # -------- Tool execution: Web + RAG --------\n"
    "        web_results = \"\"\n"
    "        if requires_web_search and web_search_query:\n"
    "            try:\n"
    "                raw = await self._web_search.search(str(web_search_query), max_results=5)\n"
    "                web_results = \"\\n\".join(\n"
    "                    f\"- {r.get('title', '')}: {r.get('content', '')}\" for r in raw\n"
    "                )\n"
    "            except Exception:\n"
    "                logger.exception(\"Web search failed (two-node router flow)\")\n"
    "                web_results = \"\"\n"
)

NEW3 = (
    "        # -------- Tool execution: Web + RAG --------\n"
    "        web_results = \"\"\n"
    "        if requires_web_search and web_search_query:\n"
    "            try:\n"
    "                raw = await self._web_search.search(\n"
    "                    str(web_search_query),\n"
    "                    max_results=5,\n"
    "                    force_scrape=_is_local_msg,\n"
    "                    scrape_top_n=2,\n"
    "                )\n"
    "                parts = []\n"
    "                for r in raw:\n"
    "                    title = r.get(\"title\", \"\")\n"
    "                    scraped = r.get(\"scraped_content\", \"\")\n"
    "                    snippet = r.get(\"content\", \"\")\n"
    "                    if scraped:\n"
    "                        parts.append(f\"### {title}\\n{scraped}\")\n"
    "                    else:\n"
    "                        parts.append(f\"- {title}: {snippet}\")\n"
    "                web_results = \"\\n\\n\".join(parts)\n"
    "            except Exception:\n"
    "                logger.exception(\"Web search failed (two-node router flow)\")\n"
    "                web_results = \"\"\n"
)

# ===========================================================================
# PATCH 4: Inject extracted_traits + source_signal into Node 2 system prompt
# ===========================================================================
OLD4 = (
    "        system_extra_parts = [\n"
    "            MAIN_SYSTEM_INSTRUCTION,\n"
    "            PROMPT_BY_STATE[state_id],\n"
    "            OUTPUT_FORMAT_PROMPT if state_id == 3 else \"\",\n"
    "            f\"[Router JSON]:\\n{json.dumps(node1, ensure_ascii=False)}\",\n"
    "            f\"[Extracted Data]: score={score}, group={group}, interest_or_subject={interest_or_subject}, city_preference={city_preference}\",\n"
    "            f\"[Missing Requirements]: {missing_requirements}\",\n"
    "            f\"[Asked Fields]: {asked_fields}\",\n"
    "            f\"[Vector Memory Context]:\\n{memory_block}\" if memory_block else \"\",\n"
    "        ]\n"
)

NEW4 = (
    "        # Build traits context block.\n"
    "        traits_block = \"\"\n"
    "        if extracted_traits:\n"
    "            traits_lines = \"\\n\".join(f\"  - {t}\" for t in extracted_traits)\n"
    "            traits_block = (\n"
    "                \"[extracted_traits - istifadecinin yaddashda saxlanilan xususiyyetleri\\n\"\n"
    "                \" (bunlari unutma, cavabini bu kontekst uzerinden qur)]:\\n\"\n"
    "                + traits_lines\n"
    "            )\n"
    "\n"
    "        # Source signal triggers HYBRID AWARENESS rule in the prompt.\n"
    "        source_signal = \"\"\n"
    "        if source_used in (\"hybrid\", \"web\"):\n"
    "            source_signal = (\n"
    "                f\"[source_used]: {source_used} - \"\n"
    "                \"Cavabinda 1-2 real heyat faktini (real sirket adi, real maas diapazonu, \"\n"
    "                \"real hadise/statistika) aciq qeyd et ki menbet surbuti olarsin.\"\n"
    "            )\n"
    "\n"
    "        system_extra_parts = [\n"
    "            MAIN_SYSTEM_INSTRUCTION,\n"
    "            PROMPT_BY_STATE[state_id],\n"
    "            OUTPUT_FORMAT_PROMPT if state_id == 3 else \"\",\n"
    "            f\"[Router JSON]:\\n{json.dumps(node1, ensure_ascii=False)}\",\n"
    "            f\"[Extracted Data]: score={score}, group={group}, interest_or_subject={interest_or_subject}, city_preference={city_preference}\",\n"
    "            f\"[Missing Requirements]: {missing_requirements}\",\n"
    "            f\"[Asked Fields]: {asked_fields}\",\n"
    "            traits_block,\n"
    "            source_signal,\n"
    "            f\"[Vector Memory Context]:\\n{memory_block}\" if memory_block else \"\",\n"
    "        ]\n"
)

patches = [
    (OLD1, NEW1, "PATCH 1: extracted_traits accumulation"),
    (OLD2, NEW2, "PATCH 2: local-context web gate"),
    (OLD3, NEW3, "PATCH 3: scraped web results enrichment"),
    (OLD4, NEW4, "PATCH 4: traits + source_signal in system prompt"),
]

all_ok = True
for old, new, name in patches:
    if old in content:
        content = content.replace(old, new, 1)
        print(f"SUCCESS: {name}")
    else:
        print(f"ERROR: {name} -- pattern not found in file")
        all_ok = False

with open(FILE, "w", encoding="utf-8", newline="\n") as f:
    f.write(content)

if all_ok:
    print("All patches applied successfully.")
else:
    print("Some patches failed -- review above errors.")
