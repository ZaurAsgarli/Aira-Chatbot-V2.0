from __future__ import annotations

import asyncio
import json
import logging
import re
import uuid
from typing import Any

from src.api.schemas import ChatResponse
from src.config import settings
from src.database.manager import DatabaseManager
from src.prompts.system_prompts import (
    MAIN_SYSTEM_INSTRUCTION,
    NO_MATCH_PROTOCOL,
    OUTPUT_FORMAT_PROMPT,
    PROMPT_BY_STATE,
    PERSONA_A_LAYER,
    PERSONA_B_LAYER,
)
from src.services.fsm_controller import (
    FsmState,
    UserFacts,
    guest_productive_turn_should_block,
    is_guest_user,
    is_pure_greeting,
    merge_facts_from_conversation,
    member_profiling_cap_reached,
    needs_admission_architect_flow,
)
from src.services.llm_service import AiraLLMService
from src.services.web_search_service import WebSearchService

logger = logging.getLogger(__name__)

WARM_GATEKEEPER_REPLY = (
    "Salam! Mən Aira, sənin fərdi karyera memarınam. Bu gün gələcəyin üçün hansı təməli qoyuruq?"
)

GUEST_CONVERSION_HOOK = (
    "Sənin üçün dərin analiz və universitet uyğunluğu matrisini hazırladım. "
    "Premium qeydiyyatdan keçərək tam “Architect Plan”ı yaddaşında saxla və növbəti addımı avtomatlaşdır."
)


class AIOrchestrator:
    """
    Aira 2.0 — FSM-driven orchestrator:
      State 1 — Warm Gatekeeper (greeting-only; fixed reply; no tools).
      State 2 — Data Architect (facts, validation, web search for DİM; no Builder output).
      State 3 — Builder Architect (web + RAG; Builder Blueprint).

    Preserves: guest metering, member vector memory, async context storage.
    """

    def __init__(
        self,
        db_manager: DatabaseManager,
    ) -> None:
        self._llm = AiraLLMService(db_session=None)
        self._db = db_manager
        self._web_search = WebSearchService()
        self._sessions: dict[str, dict[str, Any]] = {}
        self._lock = asyncio.Lock()

    async def generate_response(self, user_id: str, message: str, session_id: str | None) -> ChatResponse:
        return await self._generate_response_two_node(user_id=user_id, message=message, session_id=session_id)

    async def _generate_response_two_node(
        self,
        user_id: str,
        message: str,
        session_id: str | None,
    ) -> ChatResponse:
        sid = session_id or f"{user_id}:default"
        msg = (message or "").strip()
        interaction_id = str(uuid.uuid4())
        is_guest = is_guest_user(user_id)

        # Load per-session context.
        async with self._lock:
            ctx = dict(self._sessions.get(sid, {}))

        history: list[dict[str, str]] = list(ctx.get("history", []))
        asked_fields: list[str] = list(ctx.get("asked_fields", []))

        # For strict admission gating: only allow STATE 3 city logic if the user explicitly mentioned a city.
        def _city_explicitly_mentioned(text: str) -> bool:
            t = (text or "").casefold()
            city_markers = [
                "baki",
                "bakı",
                "gencə",
                "gəncə",
                "ganja",
                "sumqayit",
                "sumqayıt",
                "sumqayit",
                "mingəçevir",
                "mingacevir",
                "şəki",
                "sheki",
                "şamaxı",
                "shamaxi",
                "lənkəran",
                "lenkeran",
                "quba",
                "quba",
                "zaqatala",
                "zəqəta",
                "zagatala",
            ]
            return any(m in t for m in city_markers)

        user_text_blob = msg + " " + " ".join(
            (m.get("content") or "") for m in history if (m.get("role") == "user")
        )

        # Vector memory for Members (used by Node 1 routing + Node 2 generation).
        if self._db and msg and settings.ENABLE_VECTOR_SEARCH and not is_guest:
            # Fire-and-forget keyword memory persistence.
            asyncio.create_task(self._store_user_context_background(user_id=user_id, message=msg))

        memory_block = await self._load_vector_memory_block(user_id, is_guest)
        vector_memory_context_for_router = memory_block

        # -------- NODE 1: Cognitive Router --------
        node1 = await self._llm.analyze_intent_and_extract(
            message=msg,
            context={
                "asked_fields": asked_fields,
                "conversation_history": history,
                "vector_memory_context": vector_memory_context_for_router,
            },
        )

        target_state = str(node1.get("target_state", "STATE_2"))
        persona_type = str(node1.get("persona_type", "unknown"))
        extracted_data = node1.get("extracted_data", {}) if isinstance(node1.get("extracted_data", {}), dict) else {}
        missing_requirements = node1.get("missing_requirements", []) if isinstance(node1.get("missing_requirements", []), list) else []
        tool_triggers = node1.get("tool_triggers", {}) if isinstance(node1.get("tool_triggers", {}), dict) else {}

        # --- MEMORY FIX: extract_traits accumulation ---
        new_traits: list[str] = node1.get("extracted_traits", [])
        if not isinstance(new_traits, list):
            new_traits = []
        prev_traits: list[str] = ctx.get("extracted_traits", [])
        extracted_traits: list[str] = list(dict.fromkeys(prev_traits + new_traits))
        ctx["extracted_traits"] = extracted_traits

        score = extracted_data.get("score", None)
        group = extracted_data.get("group", None)
        interest_or_subject = extracted_data.get("interest_or_subject", None)
        city_preference = extracted_data.get("city_preference", None)

        # Normalize group/score types.
        try:
            score = int(score) if score is not None else None
        except Exception:
            score = None
        try:
            group = int(group) if group is not None else None
        except Exception:
            # Sometimes router may output group as "3" string.
            try:
                group = int(str(group).strip()) if group is not None else None
            except Exception:
                group = None

        interest_or_subject = str(interest_or_subject).strip() if interest_or_subject else None
        city_preference = str(city_preference).strip() if city_preference else None

        # Safety guard: STATE_3 requires core admission + psychometric readiness,
        # and IMPORTANT: city must be explicitly mentioned (no guessing).
        city_explicit = _city_explicitly_mentioned(user_text_blob)
        state3_ready = score is not None and group is not None and interest_or_subject and city_preference and city_explicit
        if target_state == "STATE_3" and not state3_ready:
            target_state = "STATE_2"
            missing_requirements = []
            if score is None:
                missing_requirements.append("score")
            if group is None:
                missing_requirements.append("group")
            if not interest_or_subject:
                missing_requirements.append("interest_or_subject")
            if not city_preference:
                missing_requirements.append("city_preference")
            if city_preference and not city_explicit:
                # Router may have guessed a city; we only ask when it's truly missing.
                missing_requirements.append("city_preference")

        # Compliance guard for STATE 1:
        # STATE 1 is ONLY for greeting-only messages. If the router misclassifies,
        # force STATE 2 so we don't prematurely “warm-greet” when the user asked a real question.
        if target_state == "STATE_1" and not is_pure_greeting(msg):
            target_state = "STATE_2"

        # GUCA 3.0 tool injection: no roadmaps/tech-stack in STATE 2, but allow
        # a targeted web search when the message is local-context (AZ market/DIM).
        _local_kws = [
            "azerbaycan", "azerbaycan", "dim",
            "maas", "kecid bal",
            "realliqinda", "yerli bazar",
        ]
        _local_kws_az = [
            "azərbaycan", "azerbaycan", "dim", "maaş", "keçid bal",
            "reallığında", "yerli bazar", "gəncə", "bakı", "sumqayıt",
        ]
        _msg_lower = msg.casefold()
        _is_local_msg = any(kw in _msg_lower for kw in _local_kws + _local_kws_az)

        if target_state != "STATE_3":
            if _is_local_msg and interest_or_subject:
                tool_triggers = {
                    "requires_web_search": True,
                    "web_search_query": f"{interest_or_subject} {msg[:80]} Azərbaycan 2025",
                    "requires_rag": False,
                }
            else:
                tool_triggers = {
                    "requires_web_search": False,
                    "web_search_query": None,
                    "requires_rag": False,
                }
        else:
            # For STATE_3 non-local, keep router decision as-is.
            pass

        # -------- Fact override (refresh web when score/group changes) --------
        prev_facts = ctx.get("facts", {}) if isinstance(ctx.get("facts", {}), dict) else {}
        prev_score = prev_facts.get("score")
        prev_group = prev_facts.get("group")
        score_changed = (prev_score is not None and score is not None and prev_score != score)
        group_changed = (prev_group is not None and group is not None and prev_group != group)

        requires_web_search = bool(tool_triggers.get("requires_web_search", False))
        web_search_query = tool_triggers.get("web_search_query", None)
        requires_rag = bool(tool_triggers.get("requires_rag", False))

        if score_changed or group_changed:
            requires_web_search = True
            if not web_search_query:
                web_search_query = f"DİM {group} qrup keçid balları 2024 2025 Azərbaycan"

        if requires_web_search and (not web_search_query or not str(web_search_query).strip()):
            requires_web_search = False
            web_search_query = None

        if requires_rag and not interest_or_subject:
            requires_rag = False

        # Persist facts into active context (so Node 2 + asked_fields see latest truth).
        ctx["facts"] = {
            "score": score,
            "group": group,
            "interest_or_subject": interest_or_subject,
            "city_preference": city_preference,
        }

        # -------- Guest/Member turn metering --------
        turn_count = int(ctx.get("turn_count", 0))
        # STATE_1 doesn't count as productive for guests.
        if not (is_guest and target_state == "STATE_1"):
            # Count any non-empty message except warm-gatekeeper for guests.
            if target_state != "STATE_1":
                turn_count += 1
        ctx["turn_count"] = turn_count

        # -------- Tool execution: Web + RAG --------
        web_results = ""
        if requires_web_search and web_search_query:
            try:
                raw = await self._web_search.search(
                    str(web_search_query),
                    max_results=5,
                    force_scrape=_is_local_msg,
                    scrape_top_n=2,
                )
                parts = []
                for r in raw:
                    title = r.get("title", "")
                    scraped = r.get("scraped_content", "")
                    snippet = r.get("content", "")
                    if scraped:
                        parts.append(f"### {title}\n{scraped}")
                    else:
                        parts.append(f"- {title}: {snippet}")
                web_results = "\n\n".join(parts)
            except Exception:
                logger.exception("Web search failed (two-node router flow)")
                web_results = ""

        rag_results = ""
        source_used: str = "local"
        if requires_rag and self._db and settings.ENABLE_VECTOR_SEARCH:
            try:
                rag_query = f"{interest_or_subject or ''} {msg}".strip()
                query_emb = await self._embed_text(rag_query)
                matched = await self._db.search_career_vectors(query_embedding=query_emb, limit=3)
                if matched:
                    rag_results = "\n\n---\n\n".join(
                        f"İxtisas: {c['title']}\nTəsvir: {c['description']}\nYol xəritəsi: {c['roadmap']}"
                        for c in matched
                    )
                else:
                    rag_results = NO_MATCH_PROTOCOL
            except Exception:
                logger.exception("RAG retrieval failed (two-node router flow)")
                rag_results = NO_MATCH_PROTOCOL

        if requires_web_search and requires_rag:
            source_used = "hybrid"
        elif requires_web_search:
            source_used = "web"
        elif requires_rag:
            source_used = "vector"

        # -------- NODE 2: Architect Generator --------
        # STATE 1: dynamic warm greeting (still no advice / no tools / no admission data).
        if target_state == "STATE_1":
            state_id = 1
            max_tokens = 180
            system_extra = "\n\n".join(
                p
                for p in [
                    MAIN_SYSTEM_INSTRUCTION,
                    PROMPT_BY_STATE[state_id],
                    f"[Router JSON]:\n{json.dumps(node1, ensure_ascii=False)}",
                ]
                if p
            )
            reply, updated_ctx = await self._run_llm(
                user_id=user_id,
                message=msg,
                ctx=ctx,
                history=history,
                system_extra=system_extra,
                max_tokens=max_tokens,
                model_name="gpt-4o",
            )
            # Ensure we return only greeting content in STATE 1 (model should respect prompt bans).
            self._record_turn(ctx, msg, reply)
            return await self._persist_and_respond(
                sid,
                updated_ctx,
                reply,
                [],
                "local",
                interaction_id=interaction_id,
            )

        # Build Node 2 system prompt with FSM constraints.
        if target_state == "STATE_2":
            state_id = 2
            max_tokens = 1600
        elif target_state == "STATE_3":
            state_id = 3
            max_tokens = 4200
        else:
            state_id = 2
            max_tokens = 900

        # Build traits context block.
        traits_block = ""
        if extracted_traits:
            traits_lines = "\n".join(f"  - {t}" for t in extracted_traits)
            traits_block = (
                "[extracted_traits - istifadecinin yaddashda saxlanilan xususiyyetleri\n"
                " (bunlari unutma, cavabini bu kontekst uzerinden qur)]:\n"
                + traits_lines
            )

        # Source signal triggers HYBRID AWARENESS rule in the prompt.
        source_signal = ""
        if source_used in ("hybrid", "web"):
            source_signal = (
                f"[source_used]: {source_used} - "
                "Cavabinda 1-2 real heyat faktini (real sirket adi, real maas diapazonu, "
                "real hadise/statistika) aciq qeyd et ki menbet surbuti olarsin."
            )

        persona_block = ""
        if persona_type == "A":
            persona_block = PERSONA_A_LAYER
        elif persona_type == "B":
            persona_block = PERSONA_B_LAYER

        system_extra_parts = [
            MAIN_SYSTEM_INSTRUCTION,
            PROMPT_BY_STATE[state_id],
            OUTPUT_FORMAT_PROMPT if state_id == 3 else "",
            f"[Router JSON]:\n{json.dumps(node1, ensure_ascii=False)}",
            f"[Extracted Data]: score={score}, group={group}, interest_or_subject={interest_or_subject}, city_preference={city_preference}",
            f"[Missing Requirements]: {missing_requirements}",
            f"[Asked Fields]: {asked_fields}",
            persona_block,
            traits_block,
            source_signal,
            f"[Vector Memory Context]:\n{memory_block}" if memory_block else "",
        ]

        if web_results:
            system_extra_parts.append(f"[Veb Axtarış Nəticələri]:\n{web_results}")
        if rag_results:
            system_extra_parts.append(f"[Daxili Karyera Bazası / RAG]:\n{rag_results}")

        system_extra = "\n\n".join(p for p in system_extra_parts if p)

        text, updated_ctx = await self._run_llm(
            user_id=user_id,
            message=msg,
            ctx=ctx,
            history=history,
            system_extra=system_extra,
            max_tokens=max_tokens,
            model_name="gpt-4o",
        )

        # STATE 2: no hard formatter rewrite.
        # Node 2 prompt controls structure + dynamic questions placement.

        # asked_fields: never ask the same missing requirements twice.
        if target_state == "STATE_2" and missing_requirements:
            cur = set(updated_ctx.get("asked_fields", []))
            cur.update([str(x) for x in missing_requirements])
            updated_ctx["asked_fields"] = sorted(cur)

        # Guest conversion hook after final recommendation.
        if is_guest and target_state == "STATE_3" and GUEST_CONVERSION_HOOK not in text:
            text = text.rstrip() + "\n\n" + GUEST_CONVERSION_HOOK

        return await self._persist_and_respond(
            sid,
            updated_ctx,
            text,
            [],
            source_used,
            interaction_id=interaction_id,
        )

    # NOTE: Previously used strict micro-format enforcement for STATE 2.
    # GUCA 3.0 advanced now requires Value-First + Inquiry-Second with longer responses,
    # so we intentionally do NOT rewrite STATE 2 output at runtime.

    def _missing_copy(self, facts: UserFacts) -> str:
        parts: list[str] = []
        if facts.score is None:
            parts.append("DİM balı / topladığın bal")
        if facts.group is None:
            parts.append("qrup (1–5)")
        # Discovery-only: ask for missing admission and psychometric pieces, but never produce roadmap.
        psych_parts: list[str] = []
        if not (facts.interest or "").strip():
            psych_parts.append("maraqlandığın istiqamət (məs: logic/math vs design/creative vs IT alt-sahə)")
        # City is not parsed yet; ask for it when building admission funnel.
        city_part = "oxumaq istədiyin şəhər (yoxdursa ən yaxın şəhər)"
        if city_part not in psych_parts:
            psych_parts.append(city_part)

        return (
            "Çatışmayan məlumat: "
            + (" və ".join(parts) if parts else "—")
            + ". Lazımdır: "
            + (" və ".join(psych_parts) if psych_parts else "—")
            + ". "
            + "Qısa və nəzakətlə soruş; roadmap və tech-stack vermə."
        )

    def _discovery_missing_copy(self, is_guest: bool, facts: UserFacts) -> str:
        # Non-admission: focus on field selection + psychometric anchor.
        # Guest should ask fewer questions; Member can ask more.
        base = []
        if not (facts.interest or "").strip():
            base.append("marağını 1 cümlə ilə: AI-in gələcəyi sənə daha çox hansı hissədə maraqlıdır (məntiq/riyaziyyat, dizayn/yanaşma, yoxsa praktiki məhsullar)?")
        # Always ask for a minimal psychometric anchor: subjects they like/excel at (proxy).
        base.append("3 fənn/mövzu yaz (məs: riyaziyyat/məntiq, ingilis, dizayn, tarix və s.) — ən çox sevdiklərini seç.")
        if not is_guest:
            base.append("oxumağı düşünürsənsə hansı şəhərə üstünlük verirsən?")
        return "Discovery sualları: " + " " .join(base) + " (Tech-stack/roadmap yox, yalnız aydınlaşdırma.)"

    def _profiling_note(self, turn_count: int) -> str:
        if member_profiling_cap_reached(turn_count):
            return (
                "[Dialoq limiti]: Artıq çox raund keçib. İstifadəçidən bir dəfəlik konkret IT istiqaməti tələb et; "
                "yenidən eyni sualı təkrarlamadan."
            )
        return ""

    def _segmentation_note(self, is_guest: bool, turn_count: int, turbo: bool) -> str:
        if is_guest:
            return (
                "[GUEST_MODE]: Fast-track — 3–4 məhsuldar addımda profili tamamla. "
                "Salam STATE üçün turn sayılmır. Roadmap yalnız STATE 3-də."
            )
        if turbo:
            return "[MEMBER_MODE]: TURBO — bal+qrup+istiqamət hazırdır; kəşfiyyatı qısalt."
        return "[MEMBER_MODE]: Progressive profiling — lazım olsa dərin suallar (maks ~15 məhsuldar raund)."

    def _state2_system(
        self,
        facts: UserFacts,
        memory_block: str,
        web_block: str,
        rag_block: str,
        mode_note: str,
        profiling_note: str,
        ask_missing: str,
    ) -> str:
        parts = [
            MAIN_SYSTEM_INSTRUCTION,
            PROMPT_BY_STATE[2],
            mode_note,
            profiling_note,
            ask_missing,
            f"[Çıxarılmış faktlar]: bal={facts.score}, qrup={facts.group}, istiqamət={facts.interest}",
            memory_block,
            "[Veb axtarış (DİM / qəbul — etibarlı rəqəmlər)]:\n" + web_block,
        ]
        if rag_block:
            parts.append("[RAG]: " + rag_block)
        return "\n\n".join(p for p in parts if p)

    def _state3_system(
        self,
        facts: UserFacts,
        memory_block: str,
        web_block: str,
        rag_block: str,
        mode_note: str,
    ) -> str:
        return "\n\n".join(
            [
                MAIN_SYSTEM_INSTRUCTION,
                PROMPT_BY_STATE[3],
                OUTPUT_FORMAT_PROMPT,
                mode_note,
                f"[Profil]: bal={facts.score}, qrup={facts.group}, istiqamət={facts.interest}",
                memory_block,
                "[Veb axtarış — qəbul və universitet reallığı]:\n" + web_block,
                "[Daxili Karyera Bazası / RAG]:\n" + rag_block,
            ]
        )

    def _field_mentor_system(
        self,
        facts: UserFacts,
        memory_block: str,
        rag_block: str,
        mode_note: str,
    ) -> str:
        return "\n\n".join(
            [
                MAIN_SYSTEM_INSTRUCTION,
                PROMPT_BY_STATE[4],
                mode_note,
                f"[Çıxarılmış faktlar]: bal={facts.score}, qrup={facts.group}, istiqamət={facts.interest}",
                memory_block,
                "[Daxili Karyera Bazası / RAG]:\n" + rag_block,
            ]
        )

    async def _load_vector_memory_block(self, user_id: str, is_guest: bool) -> str:
        if is_guest or not self._db or not settings.ENABLE_VECTOR_SEARCH:
            return ""
        try:
            recent = await self._db.get_recent_user_context(user_id=user_id, limit=10)
            if not recent:
                return ""
            lines = "\n".join(f"- {log}" for log in recent)
            return (
                "[Vector Memory Context — istifadəçi tarixçəsi]:\n"
                f"{lines}\n"
                "(Bu faktlar mövcuddursa təkrar soruşma; yeni mesaj ilə ziddiyyət varsa yeni mesaja üstünlük ver.)"
            )
        except Exception:
            logger.exception("Failed to load vector memory for prompt")
            return ""

    @staticmethod
    def _record_turn(ctx: dict[str, Any], user_msg: str, assistant_msg: str) -> None:
        if "history" not in ctx:
            ctx["history"] = []
        ctx["history"].append({"role": "user", "content": user_msg})
        ctx["history"].append({"role": "assistant", "content": assistant_msg})

    async def _run_llm(
        self,
        user_id: str,
        message: str,
        ctx: dict[str, Any],
        history: list[dict[str, str]],
        system_extra: str,
        max_tokens: int = 1500,
        model_name: str | None = None,
    ) -> tuple[str, dict[str, Any]]:
        return await self._llm.process_message(
            user_id=user_id,
            message=message,
            session_context=ctx,
            history=history,
            system_prompt=system_extra,
            max_tokens=max_tokens,
            model_name=model_name,
        )

    async def _persist_and_respond(
        self,
        sid: str,
        ctx: dict[str, Any],
        text: str,
        chips: list[str],
        source: str,
        interaction_id: str,
    ) -> ChatResponse:
        async with self._lock:
            self._sessions[sid] = ctx
        return ChatResponse(
            response=text,
            chips=chips,
            source_used=source,
            interaction_id=interaction_id,
        )

    async def _store_user_context_background(self, user_id: str, message: str) -> None:
        try:
            keywords = self._extract_keywords(message)
            if not keywords:
                return
            content = ", ".join(keywords)
            embedding = await self._embed_text(content)
            if embedding:
                await self._db.save_user_context(user_id=user_id, content=content, embedding=embedding)
        except Exception:
            logger.exception("Failed to persist user vector context")

    async def _embed_text(self, text: str) -> list[float]:
        try:
            resp = await self._llm.client.embeddings.create(
                model="text-embedding-3-small",
                input=text,
            )
            return list(resp.data[0].embedding)
        except Exception:
            logger.warning("Embedding generation failed; using zero vector fallback")
            return [0.0] * 1536

    @staticmethod
    def _extract_keywords(message: str) -> list[str]:
        tokens = re.findall(r"[A-Za-z0-9_/\-əöüğıİƏÖÜĞŞÇ]{3,}", message.casefold())
        stop = {"the", "and", "for", "with", "from", "this", "that", "you", "your", "amma", "ve", "bir", "ucun", "olar"}
        uniq: list[str] = []
        for tok in tokens:
            if tok in stop:
                continue
            if tok not in uniq:
                uniq.append(tok)
        return uniq[:12]
