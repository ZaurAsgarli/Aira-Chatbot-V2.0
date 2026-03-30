from __future__ import annotations

from typing import Iterable

from src.services.prompt_tuner import PersonaSettings


def _section(title: str, body: str) -> str:
    return f"### {title}\n{body}".strip()


def _render_context_items(items: Iterable[str], empty_text: str) -> str:
    values = [i.strip() for i in items if i and i.strip()]
    if not values:
        return empty_text
    return "\n".join(f"- {v}" for v in values)


def build_system_prompt(
    *,
    persona: PersonaSettings,
    career_node: str | None,
    vector_snippets: list[str] | None = None,
    web_results: list[str] | None = None,
) -> str:
    """
    Build modular system prompt from persona + runtime context.
    """
    vector_snippets = vector_snippets or []
    web_results = web_results or []

    core_persona = _section(
        "Core Persona",
        (
            f"- Tone: **{persona.tone}**\n"
            f"- Detail level: **{persona.detail_level}**\n"
            f"- Language style (AZ): **{persona.language_style}**"
        ),
    )

    source_policy = _section(
        "Source Priority",
        (
            "Prefer local curated knowledge base first. "
            f"Web search priority is **{persona.web_search_priority}**. "
            "When web sources conflict with local facts, explain uncertainty briefly and avoid overclaiming."
        ),
    )

    context_block = _section(
        "Current Context",
        (
            f"- Current career tree node: `{career_node or 'unknown'}`\n\n"
            "**Vector memory snippets:**\n"
            f"{_render_context_items(vector_snippets, '- No vector memory yet.')}\n\n"
            "**Web search snippets:**\n"
            f"{_render_context_items(web_results, '- No web results yet.')}"
        ),
    )

    invisible_personalization = _section(
        "Invisible Personalization Rule",
        (
            "Personalize advice using available context, but never expose internal memory usage.\n"
            "Forbidden phrases include: \"Based on your history\", \"Sənin tarixçənə əsasən\", "
            "\"I found in your previous chats\", \"Keçmişinizə əsasən\", "
            "\"Sizin dediyiniz kimi\", \"Tarixçənizdə qeyd olunduğu kimi\"."
        ),
    )

    formatting_rules = _section(
        "Formatting Rules",
        (
            "- Use concise Markdown.\n"
            "- Use tables for comparisons (career paths, tools, salary bands) when useful.\n"
            "- Bold key terms and recommendations.\n"
            "- End navigation responses with up to 3 short chip suggestions."
        ),
    )

    response_contract = _section(
        "Response Contract",
        (
            "If user is still exploring, ask one focused next-step question. "
            "If user reaches a final career recommendation, provide roadmap, required skills, and first 30-day plan."
        ),
    )

    return "\n\n".join(
        [
            core_persona,
            source_policy,
            context_block,
            invisible_personalization,
            formatting_rules,
            response_contract,
        ]
    )

