import json
import logging
from typing import Dict, Any, List
from openai import AsyncOpenAI
from src.config import settings

logger = logging.getLogger(__name__)

class AiraLLMService:
    """
    Direct LLM Service wrapper for Aira Orchestrator.
    Handles calling GPT models with the provided RAG context.
    """
    def __init__(self, db_session=None):
        self.client = AsyncOpenAI(api_key=settings.OPENAI_API_KEY)
        self.model = settings.OPENAI_MODEL_NAME

    async def _summarize_history(self, history: List[Dict[str, str]]) -> List[Dict[str, str]]:
        """Summarize long histories to save token expenditures strictly."""
        if len(history) <= 6:
            return history
        # Retrieve recent most context.
        return history[-6:]

    async def process_message(
        self,
        user_id: str,
        message: str,
        session_context: Dict[str, Any],
        history: List[Dict[str, str]],
        system_prompt: str = None,
        max_tokens: int = 1500,
        model_name: str | None = None,
    ) -> tuple[str, dict]:
        """
        Directly send the constructed RAG message to the model.
        The orchestrator has already prepared the full context in `message`.
        """
        sys_msg = system_prompt or "Sən Aira-san - təcrübəli və fəaliyyət yönümlü (Builder) İT karyera bələdçisisən. Həmişə hədəfə yönəlik, aydın və praktik məsləhətlər verirsən."
        messages = [{"role": "system", "content": sys_msg}]
        messages.extend(await self._summarize_history(history))
        messages.append({"role": "user", "content": message})
        
        try:
            completion = await self.client.chat.completions.create(
                model=model_name or self.model,
                messages=messages,
                temperature=0.15,
                max_tokens=max_tokens
            )
            response_text = completion.choices[0].message.content
            if not response_text:
                response_text = "Təəssüf ki, cavab generasiya edə bilmədim."
                
            # Persist ephemeral history
            if "history" not in session_context:
                session_context["history"] = []
            session_context["history"].append({"role": "user", "content": message})
            session_context["history"].append({"role": "assistant", "content": response_text})
            
        except Exception as e:
            logger.error(f"LLM Generation failed: {e}")
            response_text = "Sualınızı cavablandırarkən xəta baş verdi. Zəhmət olmasa bir az sonra yenidən cəhd edin."
            
        return response_text, session_context

    async def analyze_intent_and_extract(
        self,
        message: str,
        context: Dict[str, Any],
    ) -> Dict[str, Any]:
        """
        Node 1: Cognitive Router
        Returns strict JSON describing:
          - detected_intent
          - extracted_data (score/group/interest/city)
          - missing_requirements
          - target_state
          - reasoning_for_questions (why the next Socratic questions are needed)
          - tool_triggers (web/rag)
        """
        router_model = "gpt-4o-mini"
        system_prompt = """Sən Aira 2.0 Router-san. Məqsəd: hər mesajı GUCA 3.0 FSM-ə düzgün yerləşdirmək.

QAYDA: Çıxışını yalnız və yalnız aşağıdakı JSON sxemi ilə ver. Heç vaxt JSON xaricində mətn vermə.

FSM states:
  STATE_1: Warm Gatekeeper — yalnız salam. NO advice/NO roadmap/NO score-group sualı.
  STATE_2: Socratic Discovery — yalnız kəşfiyyat sualları. NO roadmap/NO tech-stack/NO university matrix.
  STATE_3: Massive Analytical Synthesis — 800+ words, University Matrix, probability tiers, deep roadmap.

PERSONA TİPİ AŞKARLANMASI (persona_type):
- PERSONA_A (Abituriyent/Tələbə): İstifadəçi "bal", "DİM", "qrup" (1/2/3/4), "universitetə qəbul",
  "keçid balı" kimi açar sözlər işlədibsə → persona_type = "A".
- PERSONA_B (Professional/Switcher): İstifadəçi cari iş adı (mühasib, müəllim, menecer, sales,
  logistika, mühəndis s.), "iş dəyişmək", "upskilling", "sertifikat" istinadları etmişsə → persona_type = "B".
- Əgər heç bir əlamət yoxdursa → persona_type = "unknown".
- PERSONA_B üçün: score, group, city_preference missing_requirements-dən ÇIXARILMALIDIR.

Guclu qaydalar:
- "Exploring" vs "Deciding" ayırd et.
  - Exploring (istiqamət/field qarışıqlığı): target_state=STATE_2 olsun; missing_requirements yalnız "interest_or_subject"/subject preferences/maker persona kimi sahə-açıqlayan məlumatlar olsun. Bu mərhələdə score/group/city soruşma (logistics last).
  - Deciding (field artıq aydın, admission/logistics məhduddur): target_state=STATE_2 və missing_requirements yalnız lazım olan core admission + city məlumatları olsun. “Hansı universiteti düşünürsən?” tipli sualı vermə; universitetləri sən təklif edirsən.
- extracted_data core gating:
  STATE_3 yalnız score != null AND group != null AND interest_or_subject != null AND city_preference != null.
  İSTİSNA: PERSONA_B üçün STATE_3 gating tətbiq olunmur — interest_or_subject kifayətdir.
- Əgər istifadəçi yeni faktı düzəldirsə (score/group/city/interest), missing_requirements-i yenilə.
  Fact update varsa requires_web_search TRUE olsun (STATE_3 üçün fresh admission truth).
- Humanities sensitivity: əgər group 3 (Humanities) varsa, IT bias etmə.
- tool_triggers:
  - requires_web_search yalnız STATE_3-də admission truth üçün.
  - requires_rag yalnız STATE_3-də career/curriculum sintezi üçün.
  - STATE_2 üçün requires_web_search=false və requires_rag=false olmalıdır (STATE_2 yalnız discovery suallarıdır).
- target_state bu enum-lardan biri olmalıdır: STATE_1 | STATE_2 | STATE_3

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
  "persona_type": "A" | "B" | "unknown",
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
"""

        # Provide compact context for routing.
        user_payload = json.dumps(
            {
                "message": message,
                "asked_fields": context.get("asked_fields", []),
                "conversation_history": context.get("conversation_history", []),
                "vector_memory_context": context.get("vector_memory_context", ""),
            },
            ensure_ascii=False,
        )

        completion = await self.client.chat.completions.create(
            model=router_model,
            temperature=0.15,
            max_tokens=900,
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_payload},
            ],
        )

        raw = completion.choices[0].message.content or "{}"
        try:
            data = json.loads(raw)
        except Exception:
            data = {}

        # Minimal validation / normalization to avoid runtime crashes.
        if not isinstance(data, dict):
            data = {}

        data.setdefault("detected_intent", "career_advice")
        data.setdefault("extracted_data", {})
        data["extracted_data"].setdefault("score", None)
        data["extracted_data"].setdefault("group", None)
        data["extracted_data"].setdefault("interest_or_subject", None)
        data["extracted_data"].setdefault("city_preference", None)
        data.setdefault("missing_requirements", [])
        data.setdefault("target_state", "STATE_2")
        data.setdefault("reasoning_for_questions", "")
        data.setdefault("extracted_traits", [])
        if not isinstance(data["extracted_traits"], list):
            data["extracted_traits"] = []
        data.setdefault("persona_type", "unknown")
        if data["persona_type"] not in {"A", "B", "unknown"}:
            data["persona_type"] = "unknown"
        data.setdefault("tool_triggers", {})
        data["tool_triggers"].setdefault("requires_web_search", False)
        data["tool_triggers"].setdefault("web_search_query", None)
        data["tool_triggers"].setdefault("requires_rag", False)

        if data["target_state"] not in {"STATE_1", "STATE_2", "STATE_3"}:
            data["target_state"] = "STATE_2"

        return data