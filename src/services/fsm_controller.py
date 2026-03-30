"""
Finite State Machine (FSM) controller for Aira 2.0 interaction flow.

States (strict — no premature jumps):
  1 — Warm Gatekeeper: greeting-only; fixed mentor greeting; no advice / no profiling asks.
  2 — Data Architect: scores, groups, goals; validate facts; web search for DİM data; no full roadmap.
  3 — Builder Architect: web + local RAG present; "Wow" blueprint output.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from enum import IntEnum
from typing import Iterable


class FsmState(IntEnum):
    WARM_GATEKEEPER = 1
    DATA_ARCHITECT = 2
    BUILDER_ARCHITECT = 3
    # Ümumi sahə / karyera sualı: qəbul mühiti deyil, DİM balı tələb olunmur
    FIELD_MENTOR = 4


# Guest: user_id convention (API still requires a string)
GUEST_USER_IDS = frozenset({"guest", "anonymous", ""})


def is_guest_user(user_id: str) -> bool:
    uid = (user_id or "").strip().casefold()
    if uid in GUEST_USER_IDS:
        return True
    return uid.startswith("guest:") or uid.startswith("guest_")


@dataclass
class UserFacts:
    score: int | None = None
    group: str | None = None  # "1".."5"
    interest: str | None = None  # IT direction / field hint for RAG
    score_source: str | None = None  # debug / transparency
    group_source: str | None = None

    def has_score_and_group(self) -> bool:
        return self.score is not None and self.group is not None

    def ready_for_builder(self) -> bool:
        return self.has_score_and_group() and bool((self.interest or "").strip())


_SCORE_PATTERNS = [
    re.compile(r"(?:bal(?:ım|ı|ımda|ımdır)?|ball?|imtahan)\s*[:\-]?\s*(\d{3,4})\b", re.I),
    re.compile(r"\b(\d{3,4})\s*(?:bal|ball|balla)\b", re.I),
    re.compile(r"\b(\d{3,4})\s*(?:balım|balı|bal)\b", re.I),
]

_GROUP_PATTERNS = [
    re.compile(r"(?:qrup|qrupu|group)\s*[:\-]?\s*([1-5])\b", re.I),
    re.compile(r"\b([1-5])\s*(?: nömrəli\s*)?(?:qrup|ci\s*qrup)\b", re.I),
    re.compile(r"\bqrup\s*([1-5])\b", re.I),
]

# Roman numerals sometimes used
_ROMAN_GROUP = re.compile(r"\b(I{1,3}|IV|V)\b", re.I)
_ROMAN_MAP = {"I": "1", "II": "2", "III": "3", "IV": "4", "V": "5"}

_CORRECTION_HINT = re.compile(
    r"\b(yox|əslində|əsl|düzəliş|düz|səhv|yenidən|actually)\b",
    re.I,
)

# IT / study direction hints — user must supply *some* anchor before we pick a career vector
_INTEREST_KEYWORDS = [
    # roles
    "backend",
    "frontend",
    "fullstack",
    "full stack",
    "android",
    "ios",
    "mobil",
    "qa",
    "devops",
    "data",
    "ml",
    "ai",
    "süni intellekt",
    "kiber",
    "cyber",
    "təhlükəsizlik",
    "security",
    "şəbəkə",
    "network",
    "bulud",
    "cloud",
    "oyun",
    "game",
    "blokçeyn",
    "blockchain",
    "ux",
    "ui",
    "dizayn",
    "product",
    "biznes analitik",
    "data analyst",
    "data scientist",
    "sysadmin",
    "dəstək",
    "help desk",
    "embedded",
    "gömülü",
    "proqramlaşdırma",
    "programming",
    "developer",
    "mühəndis",
    "engineer",
    "kompüter",
    "computer",
    "informasiya texnologiya",
    "it ",
    " it",
]


def _parse_group_token(raw: str) -> str | None:
    s = raw.strip().upper()
    if s in _ROMAN_MAP:
        return _ROMAN_MAP[s]
    if len(s) == 1 and s.isdigit() and 1 <= int(s) <= 5:
        return s
    return None


def extract_facts_from_text(text: str) -> UserFacts:
    """Pull score/group from a single message (latest message wins at merge time)."""
    if not text:
        return UserFacts()
    t = text.strip()
    score: int | None = None
    group: str | None = None

    for pat in _SCORE_PATTERNS:
        m = pat.search(t)
        if m:
            try:
                val = int(m.group(1))
                if 100 <= val <= 800:
                    score = val
                    break
            except (ValueError, IndexError):
                continue

    for pat in _GROUP_PATTERNS:
        m = pat.search(t)
        if m:
            g = _parse_group_token(m.group(1))
            if g:
                group = g
                break

    if not group:
        rm = _ROMAN_GROUP.search(t)
        if rm:
            g = _parse_group_token(rm.group(1))
            if g:
                group = g

    interest = detect_interest(t)
    return UserFacts(score=score, group=group, interest=interest)


def _keyword_present(kw: str, text_cf: str) -> bool:
    """Avoid false positives for very short tokens (e.g. 'ai' inside unrelated words)."""
    k = kw.strip().casefold()
    if len(k) <= 3:
        return bool(
            re.search(
                rf"(?<![a-z0-9əöüğıışç]){re.escape(k)}(?![a-z0-9əöüğıışç])",
                text_cf,
                re.I,
            )
        )
    return k in text_cf


def detect_interest(text: str) -> str | None:
    """Return a short interest phrase if IT direction keywords appear."""
    if not text:
        return None
    low = text.casefold()
    for kw in _INTEREST_KEYWORDS:
        if _keyword_present(kw, low):
            return kw.strip()
    return None


def merge_facts_from_conversation(user_messages: Iterable[str]) -> UserFacts:
    """
    Merge facts from user messages in order; later messages override earlier ones
    when they contain explicit score/group (fact override).
    """
    merged = UserFacts()
    for msg in user_messages:
        if not (msg or "").strip():
            continue
        new = extract_facts_from_text(msg)
        correction = bool(_CORRECTION_HINT.search(msg))

        if new.score is not None:
            merged.score = new.score
            merged.score_source = "user_message"
        elif correction and merged.score is not None:
            # Explicit correction but no new number in this line — keep previous
            pass

        if new.group is not None:
            merged.group = new.group
            merged.group_source = "user_message"

        if new.interest is not None:
            merged.interest = new.interest

    return merged


def is_pure_greeting(message: str) -> bool:
    """
    STATE 1 trigger: user intent is *only* a greeting — no scores, groups, or goals.

    Examples: "Salam", "Hi", "dsalam" (typo), "hey"
    Counter-example: "Salam, balım 600" -> NOT pure greeting (academic intent).
    """
    if not message or not message.strip():
        return False

    raw = message.strip()
    low = raw.casefold()

    academic_markers = (
        "bal",
        "ball",
        "qrup",
        "qrupu",
        "dim",
        "universitet",
        "ixtisas",
        "karyera",
        "keçid",
        "imtahan",
        "maraq",
        "hədəf",
        "məqsəd",
        "qəbul",
        "bachelor",
        "magistr",
        "teqdimat",
        "nömrə",
    )
    if any(m in low for m in academic_markers):
        return False

    if re.search(r"\d{3,4}", raw):
        return False

    # Remove light punctuation for fuzzy greeting match
    cleaned = re.sub(r"[!?.]+", "", low)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()

    greetings = {
        "salam",
        "salamlar",
        "hi",
        "hello",
        "hey",
        "əleyküm salam",
        "aleykum salam",
        "sabahın xeyir",
        "axşamın xeyir",
        "günaydın",
        "necəsən",
        "necesiz",
        "hər vaxtınız xeyir",
    }

    if cleaned in greetings:
        return True

    # typos: dsalam, salammm, salaam
    if re.fullmatch(r"(?:d?s+a+l+a+m+|h+i+|h+ello+|h+ey+)", cleaned):
        return True

    if cleaned.startswith("salam") and len(cleaned) <= 12:
        return True

    return False


_ADMISSION_MARKERS = (
    "balım",
    "balim",
    " ball",
    "ball ",
    "ball:",
    " bal ",
    "bal?",
    "qrup",
    "qrupu",
    " dim",
    "dim ",
    "dim.",
    "dım",
    "universitet",
    "universitetə",
    "universitetde",
    "universitetdə",
    "qəbul",
    "qebul",
    "keçid bal",
    "kecid bal",
    "keçid",
    "kecid",
    "imtahan",
    "abityuriyent",
    "abituriyent",
    "bakalavr",
    "magistr",
    "ixtisas seç",
    "hansı ixtisas",
    "hansi ixtisas",
    "plan yeri",
    "quota",
    "dövlət imtahan",
    "dovlet imtahan",
    "kollec",
    "kollecdə",
)


def needs_admission_architect_flow(user_messages: Iterable[str], facts: UserFacts) -> bool:
    """
    True when the user is in (or entering) the university / DİM admission funnel.
    General “sahəni seçməliyəm?”, “AI-in gələcəyi necədir?” sualları üçün False.
    """
    if facts.score is not None or facts.group is not None:
        return True
    blob = " ".join((m or "").casefold() for m in user_messages if (m or "").strip())
    return any(marker in blob for marker in _ADMISSION_MARKERS)


def guest_productive_turn_should_block(turn_count: int, max_productive: int = 5) -> bool:
    """After max_productive productive turns, show conversion hook (guest)."""
    return turn_count > max_productive


def member_profiling_cap_reached(turn_count: int, cap: int = 15) -> bool:
    """Progressive profiling upper bound for authenticated users."""
    return turn_count >= cap
