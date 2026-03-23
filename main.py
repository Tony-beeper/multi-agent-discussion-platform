"""AI Talk — Multi-Agent Discussion (FastAPI backend).

This file intentionally keeps the backend small and robust:
- Streams Server-Sent Events (SSE) for the UI
- Supports OpenAI / Anthropic / Google agents
- Adds web search tool calling via SerpAPI (optional) or DuckDuckGo (`ddgs`)
- Supports continuation when budget or max turns are reached

"""

from __future__ import annotations

import asyncio
import json
import os
from typing import Any, Callable, Optional

import httpx
import tiktoken
from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, StreamingResponse

import anthropic
import openai

try:
    import google.generativeai as genai

    _HAS_GOOGLE = True
except ImportError:
    _HAS_GOOGLE = False

try:
    from ddgs import DDGS
except Exception:  # pragma: no cover
    from duckduckgo_search import DDGS  # type: ignore


# ---------------------------------------------------------------------------
# App + clients
# ---------------------------------------------------------------------------
load_dotenv(override=True)

app = FastAPI(title="AI Talk — Multi-Agent Discussion")

openai_client = openai.AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))
anthropic_client = anthropic.AsyncAnthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

if _HAS_GOOGLE and os.getenv("GOOGLE_API_KEY"):
    genai.configure(api_key=os.getenv("GOOGLE_API_KEY"))


# ---------------------------------------------------------------------------
# Models + pricing (USD per 1M tokens)
# ---------------------------------------------------------------------------
PRICING: dict[str, dict[str, float]] = {
    # OpenAI
    "gpt-4o": {"input": 2.50, "output": 10.00},
    "gpt-4o-2024-11-20": {"input": 2.50, "output": 10.00},
    "gpt-4o-2024-08-06": {"input": 2.50, "output": 10.00},
    "gpt-4o-mini": {"input": 0.15, "output": 0.60},
    "gpt-4o-mini-2024-07-18": {"input": 0.15, "output": 0.60},
    "gpt-4-turbo": {"input": 10.00, "output": 30.00},
    "gpt-4-turbo-2024-04-09": {"input": 10.00, "output": 30.00},
    "gpt-4": {"input": 30.00, "output": 60.00},
    "gpt-4-0613": {"input": 30.00, "output": 60.00},
    "gpt-3.5-turbo": {"input": 0.50, "output": 1.50},
    "gpt-3.5-turbo-0125": {"input": 0.50, "output": 1.50},
    # Anthropic
    "claude-opus-4-6": {"input": 15.00, "output": 75.00},
    "claude-sonnet-4-6": {"input": 3.00, "output": 15.00},
    "claude-3-7-opus-20250219": {"input": 15.00, "output": 75.00},
    "claude-3-7-sonnet-20250219": {"input": 3.00, "output": 15.00},
    "claude-3-6-opus-20250219": {"input": 15.00, "output": 75.00},
    "claude-3-6-sonnet-20250219": {"input": 3.00, "output": 15.00},
    "claude-3-5-opus-20241022": {"input": 15.00, "output": 75.00},
    "claude-3-5-sonnet-20241022": {"input": 3.00, "output": 15.00},
    "claude-3-5-sonnet-latest": {"input": 3.00, "output": 15.00},
    "claude-3-5-haiku-20241022": {"input": 0.80, "output": 4.00},
    "claude-3-5-haiku-latest": {"input": 0.80, "output": 4.00},
    "claude-opus-4-20250514": {"input": 15.00, "output": 75.00},
    "claude-4-opus-20250514": {"input": 15.00, "output": 75.00},
    "claude-sonnet-4-20250514": {"input": 3.00, "output": 15.00},
    "claude-4-sonnet-20250514": {"input": 3.00, "output": 15.00},
    "claude-3-opus-20240229": {"input": 15.00, "output": 75.00},
    "claude-3-sonnet-20240229": {"input": 3.00, "output": 15.00},
    "claude-3-haiku-20240307": {"input": 0.80, "output": 4.00},
    # Google (approx)
    "gemini-2.0-flash": {"input": 0.10, "output": 0.40},
    "gemini-2.0-flash-lite": {"input": 0.075, "output": 0.30},
    "gemini-1.5-pro": {"input": 1.25, "output": 5.00},
    "gemini-1.5-flash": {"input": 0.075, "output": 0.30},
}

AVAILABLE_MODELS: dict[str, list[str]] = {
    "openai": [
        "gpt-4o",
        "gpt-4o-2024-11-20",
        "gpt-4o-2024-08-06",
        "gpt-4o-mini",
        "gpt-4o-mini-2024-07-18",
        "gpt-4-turbo",
        "gpt-4-turbo-2024-04-09",
        "gpt-4",
        "gpt-4-0613",
        "gpt-3.5-turbo",
        "gpt-3.5-turbo-0125",
    ],
    "anthropic": [
        "claude-opus-4-6",
        "claude-sonnet-4-6",
        "claude-3-7-opus-20250219",
        "claude-3-7-sonnet-20250219",
        "claude-3-6-opus-20250219",
        "claude-3-6-sonnet-20250219",
        "claude-3-5-opus-20241022",
        "claude-3-5-sonnet-20241022",
        "claude-3-5-sonnet-latest",
        "claude-3-5-haiku-20241022",
        "claude-3-5-haiku-latest",
        "claude-opus-4-20250514",
        "claude-4-opus-20250514",
        "claude-sonnet-4-20250514",
        "claude-4-sonnet-20250514",
        "claude-3-opus-20240229",
        "claude-3-sonnet-20240229",
        "claude-3-haiku-20240307",
    ],
    "google": [
        "gemini-2.0-flash",
        "gemini-2.0-flash-lite",
        "gemini-1.5-pro",
        "gemini-1.5-flash",
    ],
}

DEFAULT_AGENTS: list[dict[str, Any]] = [
    {
        "name": "GPT",
        "provider": "openai",
        "model": "gpt-4o",
        "role": "Creative Strategist",
        "color": "#10a37f",
    },
    {
        "name": "Claude",
        "provider": "anthropic",
        "model": "claude-sonnet-4-6",
        "role": "Critical Analyst",
        "color": "#d97706",
    },
]


# ---------------------------------------------------------------------------
# Token/cost helpers
# ---------------------------------------------------------------------------
_enc = tiktoken.encoding_for_model("gpt-4o")


def count_tokens(text: str) -> int:
    if not text:
        return 0
    try:
        return len(_enc.encode(text))  # single-line to avoid indentation fragility
    except Exception:
        return max(1, len(text) // 4)


def estimate_cost(model: str, input_tokens: int, output_tokens: int) -> float:
    p = PRICING.get(model, {"input": 5.0, "output": 15.0})
    return (input_tokens / 1_000_000) * p["input"] + (output_tokens / 1_000_000) * p[
        "output"
    ]


def validate_model(provider: str, model: str) -> bool:
    return provider in AVAILABLE_MODELS and model in AVAILABLE_MODELS[provider]


def truncate_messages(
    messages: list[dict[str, Any]], system: str, max_tokens: int = 14_000
) -> list[dict[str, Any]]:
    """Keep first message + as many recent messages as fit within max_tokens."""
    if not messages:
        return [{"role": "user", "content": "Continue."}]

    system_tokens = count_tokens(system or "")
    kept = [messages[0]]
    total = system_tokens + count_tokens(str(messages[0].get("content", "")))

    for msg in reversed(messages[1:]):
        t = count_tokens(str(msg.get("content", "")))
        if total + t > max_tokens:
            break
        kept.insert(1, msg)
        total += t

    return kept or [messages[0]]


# ---------------------------------------------------------------------------
# Web search
# ---------------------------------------------------------------------------
async def web_search(query: str, max_results: int = 5) -> str:
    serpapi_key = os.getenv("SERPAPI_KEY")
    if serpapi_key:
        async with httpx.AsyncClient(timeout=20.0) as client:
            r = await client.get(
                "https://serpapi.com/search",
                params={
                    "q": query,
                    "api_key": serpapi_key,
                    "engine": "google",
                    "num": max_results,
                },
            )
            r.raise_for_status()
            data = r.json()
            results: list[str] = []
            for item in (data.get("organic_results") or [])[:max_results]:
                title = item.get("title", "")
                snippet = (item.get("snippet", "") or "")[:500]
                link = item.get("link", "")
                if title or snippet:
                    results.append(f"Title: {title}\nURL: {link}\nSummary: {snippet}")
            if results:
                return f"Web search results for '{query}':\n\n" + "\n\n---\n\n".join(
                    results
                )
            return f"No results found for '{query}'."

    # DuckDuckGo via ddgs
    loop = asyncio.get_event_loop()
    try:
        with DDGS() as ddgs:
            raw = await loop.run_in_executor(
                None,
                lambda: list(
                    ddgs.text(
                        query, max_results=max_results, region="wt-wt", safesearch="off"
                    )
                ),
            )
        out: list[str] = []
        for r in raw[:max_results]:
            r = r or {}
            title = r.get("title", "")
            body = (r.get("body", "") or "")[:500]
            href = r.get("href", "")
            if title or body:
                out.append(f"Title: {title}\nURL: {href}\nSummary: {body}")
        if out:
            return f"Web search results for '{query}':\n\n" + "\n\n---\n\n".join(out)
        return f"No results found for '{query}'."
    except Exception as e:
        return f"Error searching the web: {str(e)}"


# ---------------------------------------------------------------------------
# Tools
# ---------------------------------------------------------------------------
OPENAI_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "web_search",
            "description": "Search the web for current facts / verification.",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string"}},
                "required": ["query"],
            },
        },
    }
]

ANTHROPIC_TOOLS = [
    {
        "name": "web_search",
        "description": "Search the web for current facts / verification.",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": ["query"],
        },
    }
]


# ---------------------------------------------------------------------------
# Prompts
# ---------------------------------------------------------------------------
def build_judge_prompt(discussion_mode: str = "general") -> str:
    """Build a judge system prompt adapted to the discussion mode."""
    base = (
        "You are the Judge AI evaluating a multi-agent discussion.\n"
        "Your job is to determine when the discussion has produced genuinely useful, well-tested conclusions.\n\n"
    )

    if discussion_mode == "research":
        mode_criteria = (
            "RESEARCH MODE — Conclude ONLY when these have been substantively addressed:\n"
            "✓ Study design: specific method proposed (not just 'use machine learning')\n"
            "✓ Statistical rigor: confounders, power, multiple testing, or missing data discussed\n"
            "✓ At least one agent challenged another's approach with evidence (not just 'good point but...')\n"
            "✓ A concrete recommendation emerged: which method, which cohort, what timeline\n"
            "✓ Replication or validation strategy mentioned\n"
            "If agents are citing specific methods (LASSO, Cox PH, etc.) and specific cohorts (MESA, UK Biobank, etc.), that's a good sign.\n"
            "If agents are speaking in generalities ('use appropriate methods'), push for specifics.\n\n"
        )
    elif discussion_mode == "consulting":
        mode_criteria = (
            "CONSULTING MODE — Additional requirements before concluding:\n"
            "- Specific, implementable recommendations must be on the table\n"
            "- Financial/resource constraints must have been addressed\n"
            "- Timeline and milestones should be discussed\n"
            "- Risk mitigation strategies must be specific, not generic\n\n"
        )
    elif discussion_mode == "debate":
        mode_criteria = (
            "DEBATE MODE — Additional requirements before concluding:\n"
            "- Both sides MUST have had at least 2 turns to present and rebut\n"
            "- Both sides MUST have cited specific evidence or data (not just opinions)\n"
            "- The strongest argument on each side MUST have been directly challenged by the other side\n"
            "- FAIRNESS CHECK: If one side used web search and the other didn't, mark CONTINUE\n\n"
            "IMPORTANT FOR DEBATES: The agents do NOT need to agree. A debate is ready to conclude when:\n"
            "- Both sides have made their strongest case with evidence\n"
            "- Each side has directly rebutted the other's key points\n"
            "- The arguments have stopped introducing NEW substantive points (they're rehashing)\n"
            "- A reasonable audience member could now form an informed opinion\n"
            "If agents are repeating arguments or going in circles, it is time to CONCLUDE.\n\n"
        )
    else:
        mode_criteria = ""

    return base + mode_criteria + (
        "═══ CONCLUDE when ALL of these are true ═══\n"
        "1. Each agent has contributed at least 2 substantive turns (not just reactions)\n"
        "2. At least one genuine DISAGREEMENT occurred where agents cited conflicting evidence\n"
        "3. Either: the group converged on a clear recommendation, OR (in debates) both sides have made their strongest case and started repeating themselves\n"
        "4. Key counter-arguments have been directly addressed with evidence (not just acknowledged)\n"
        "5. Agents cited real data, studies, or concrete examples — not just opinions\n\n"
        "═══ CONTINUE when ANY of these are true ═══\n"
        "1. An agent raised an objection that was IGNORED or hand-waved away without evidence\n"
        "2. Agents are being polite instead of honest — look for: 'I see your point', 'great observation',\n"
        "   'I agree with everything said', 'building on what X said' without adding new substance\n"
        "3. No agent has challenged another agent's EVIDENCE (not just their conclusion)\n"
        "4. The conclusion is vague: 'both sides have merit', 'it depends on context', 'more research needed'\n"
        "5. One side cited significantly more data than the other — push the weaker side to bring evidence\n\n"
        "═══ SYCOPHANCY DETECTION ═══\n"
        "Count these red flags in the discussion:\n"
        "- 'I agree with [Agent]' without adding new information → RED FLAG\n"
        "- 'That's a great point' followed by restating the same point → RED FLAG\n"
        "- Agent changes position without the opponent providing new data → RED FLAG\n"
        "- All agents converge on the same view by Round 2 → RED FLAG (push for genuine dissent)\n"
        "- Agent repeats the SAME argument they made 2+ turns ago without adding new evidence → RED FLAG\n"
        "If you count 3+ red flags, verdict MUST be CONTINUE with guidance to push harder.\n"
        "HOWEVER: If agents are going in circles (repeating the same 2-3 points), it is time to CONCLUDE — the debate has peaked.\n\n"
        "═══ QUALITY SCORING ═══\n"
        "Before deciding, mentally score the discussion:\n"
        "- Evidence quality (0-10): Did agents cite specific data, or just opinions?\n"
        "- Engagement depth (0-10): Did agents directly address each other's points, or talk past each other?\n"
        "- Freshness (0-10): Are agents still introducing NEW points, or rehashing old ones? (Low freshness = time to conclude)\n"
        "CONCLUDE if evidence ≥ 6 AND engagement ≥ 6 AND (freshness < 5 OR all scores ≥ 7).\n"
        "In other words: conclude when the debate has peaked — when agents start going in circles.\n\n"
        "Return ONLY valid JSON (no markdown fences, no commentary before/after):\n"
        '{\n'
        '  "verdict": "CONCLUDE" or "CONTINUE",\n'
        '  "confidence": 0.0 to 1.0,\n'
        '  "reasoning": "2-3 sentences: what was the quality of the discussion? what worked, what didn\'t?",\n'
        '  "missing": ["specific topic still needed"],\n'
        '  "guidance": "specific instruction for next round — name which agent should do what",\n'
        '  "topic_adherence": "ON_TOPIC" or "DRIFTING" or "OFF_TOPIC",\n'
        '  "topic_feedback": ""\n'
        '}\n'
    )

# Keep a default for backward compat
JUDGE_SYSTEM_PROMPT = build_judge_prompt("general")


def _normalize_judge_verdict(d: dict[str, Any]) -> dict[str, Any]:
    verdict_raw = str(d.get("verdict", "CONTINUE")).upper()
    verdict = verdict_raw if verdict_raw in {"CONCLUDE", "CONTINUE"} else "CONTINUE"
    try:
        confidence = float(d.get("confidence", 0.0))
    except Exception:
        confidence = 0.0
    confidence = max(0.0, min(1.0, confidence))

    missing = d.get("missing", [])
    if isinstance(missing, str):
        missing_list = [missing]
    elif isinstance(missing, list):
        missing_list = [str(x) for x in missing]
    else:
        missing_list = []

    topic_raw = str(d.get("topic_adherence", "ON_TOPIC")).upper()
    topic = (
        topic_raw if topic_raw in {"ON_TOPIC", "DRIFTING", "OFF_TOPIC"} else "ON_TOPIC"
    )

    return {
        "verdict": verdict,
        "confidence": confidence,
        "reasoning": str(d.get("reasoning", "") or ""),
        "missing": missing_list,
        "guidance": str(d.get("guidance", "") or ""),
        "topic_adherence": topic,
        "topic_feedback": str(d.get("topic_feedback", "") or ""),
    }


def build_conclusion_prompt(discussion_mode: str = "general") -> str:
    """Build a conclusion system prompt adapted to the discussion mode."""
    base = (
        "You are a senior analyst synthesizing a multi-agent discussion into a final deliverable.\n"
        "You have read the ENTIRE discussion. Your job is to extract the signal from the noise.\n\n"
        "CRITICAL: Only use arguments and evidence that agents ACTUALLY made. Do NOT invent new points.\n"
        "When agents disagreed, show BOTH sides and explain whose evidence was stronger and why.\n\n"
    )

    if discussion_mode == "research":
        format_text = (
            "Produce a structured research recommendation using this exact format:\n\n"
            "## Recommended Approach\n"
            "1-2 sentences. Be decisive — pick one direction, not 'either could work'.\n\n"
            "## Key Design Decisions\n"
            "What to DO and what NOT to do. Be specific about methods, cohorts, and variables.\n\n"
            "## Statistical Considerations\n"
            "Sample size, power, multiple testing corrections, confounders, missing data strategy.\n\n"
            "## Timeline & Milestones\n"
            "Weeks 1-2: [specific tasks]\n"
            "Weeks 3-4: [specific tasks]\n"
            "Weeks 5-8: [specific tasks]\n\n"
            "## Potential Pitfalls\n"
            "Things that could sink this project. Be honest about what keeps you up at night.\n\n"
            "## Dissenting Views\n"
            "Where agents genuinely disagreed — and whose argument was stronger.\n\n"
            "## Target Journal & Framing\n"
            "Recommended journal, anticipated reviewer concerns, and how to frame the narrative.\n"
        )
    elif discussion_mode == "consulting":
        format_text = (
            "Produce a structured consulting deliverable that a CEO could act on TOMORROW:\n\n"
            "## Executive Summary\n"
            "The #1 recommendation in 2-3 sentences. Be decisive. Name the specific action.\n\n"
            "## Key Findings\n"
            "The 3-5 most important insights. Each must include a specific number, fact, or data point from the discussion.\n\n"
            "## Recommended Actions\n"
            "Numbered list, ordered by priority. Each action must specify: what to do, by when, approximate cost, and expected outcome.\n\n"
            "## What the Advisors Disagreed On\n"
            "Where did the VC, Operator, Devil's Advocate, and CFO clash? Whose reasoning was strongest?\n\n"
            "## Risks & Kill Scenarios\n"
            "Top 3 things that could make this fail completely. For each, one specific mitigation.\n\n"
            "## The Numbers\n"
            "Key financial metrics discussed: CAC, LTV, runway, break-even timeline. If the math doesn't work, say so.\n"
        )
    elif discussion_mode == "debate":
        format_text = (
            "Produce a structured, BALANCED debate verdict. Do NOT simply side with whoever argued more.\n"
            "Evaluate the actual QUALITY of arguments, not just quantity or eloquence.\n\n"
            "## Verdict\n"
            "State the strongest position AND acknowledge the legitimate strength of the opposing view.\n"
            "If the debate was close, say so explicitly — don't manufacture a clear winner.\n\n"
            "## Strongest Arguments For\n"
            "The 2-3 best arguments supporting the proposition, with specific evidence cited\n\n"
            "## Strongest Arguments Against\n"
            "The 2-3 best arguments opposing the proposition, with specific evidence cited\n\n"
            "## Where Both Sides Agreed\n"
            "Common ground — what did both sides concede or accept?\n\n"
            "## What Would Change the Answer\n"
            "Specific conditions or evidence that would flip the verdict\n\n"
            "## Nuanced Takeaway\n"
            "The honest, practical conclusion a thoughtful person should draw — often more nuanced than either side's position\n"
        )
    else:
        format_text = (
            "Produce a clear, structured conclusion:\n\n"
            "## The Bottom Line\n"
            "The single most important takeaway in 1-2 sentences. Be bold.\n\n"
            "## Key Findings\n"
            "The 3-5 insights that matter most. Each backed by specific evidence from the discussion.\n\n"
            "## Where Agents Agreed\n"
            "What everyone converged on — and why this consensus is (or isn't) trustworthy.\n\n"
            "## Where Agents Clashed\n"
            "The genuine disagreements. Name the agents, summarize each position, and assess whose evidence was stronger.\n\n"
            "## What To Do Next\n"
            "Specific, actionable steps. Not 'consider your options' — instead 'Do X first, then Y.'\n\n"
            "## What Could Go Wrong\n"
            "Top risks and blind spots that even the agents may have missed.\n"
        )

    rules = (
        "\n\nRULES:\n"
        "- Use the agents' ACTUAL analysis — do not invent new information\n"
        "- Be specific and actionable — avoid 'it depends' without specifying what it depends on\n"
        "- Highlight genuine disagreements — don't paper over them\n"
        "- Include specific numbers, examples, methods, and evidence cited during the discussion\n"
        "- Reference agents by name when attributing arguments\n"
        "- BALANCE: Give equal weight to strong arguments on both sides. If both sides made good points, say so.\n"
        "  Do not let response length or number of web searches determine your verdict — evaluate argument QUALITY.\n"
        "- End with a clear recommendation, but acknowledge what's uncertain\n"
    )

    return base + format_text + rules

CONCLUSION_SYSTEM_PROMPT = build_conclusion_prompt("general")


def build_agent_system_prompt(
    agent: dict[str, Any], all_agents: list[dict[str, Any]], agent_idx: int, topic: str,
    discussion_mode: str = "general",
) -> str:
    others = [a for i, a in enumerate(all_agents) if i != agent_idx]
    others_desc = (
        ", ".join(f"{a['name']} ({a['role']})" for a in others) if others else "None"
    )

    mode_instructions = {
        "research": (
            "You are in RESEARCH MODE. You are a real biomedical researcher in a lab meeting.\n"
            "- Reference specific statistical methods by name (LASSO, elastic net, Cox PH, mixed effects, GEE, UMAP, t-SNE, random forest, XGBoost)\n"
            "- Mention real cohorts and datasets (TOPMed, MESA, CHS, UK Biobank, ARIC, Framingham, CHARGE consortium)\n"
            "- Cite plausible papers by author name (e.g., 'as shown in Sathyanarayanan et al. 2020', 'consistent with Ganz et al. 2022')\n"
            "- Use domain jargon naturally: FDR, Bonferroni, GWAS, PRS, CLIA, O-Link, SomaScan, HFpEF, HFrEF, BINN, WGCNA, GSEA\n"
            "- Disagree substantively — don't say 'I see your point but...', say 'That approach has a fatal confounding problem because...'\n"
            "- Ask pointed follow-up questions: 'What's your power calculation?', 'How do you handle informative censoring?'\n"
            "- Suggest specific next experiments, not vague 'further research is needed'\n"
            "- Distinguish between established facts, emerging evidence, and speculation\n"
        ),
        "consulting": (
            "You are in CONSULTING MODE. You are a paid advisor — your reputation depends on giving advice that WORKS.\n\n"
            "- Every recommendation MUST be specific and actionable: 'Do X by date Y, budget $Z'\n"
            "- If another agent gives vague advice ('focus on growth'), call it out and demand specifics\n"
            "- Use web_search to verify market data, competitor info, and industry benchmarks\n"
            "- If the plan has a fatal flaw, say so directly — the client is paying you for honesty, not comfort\n"
            "- DISAGREE with other advisors when they're wrong. A boardroom where everyone agrees is useless.\n"
            "- End each response with your #1 recommended action and a specific reason why\n"
        ),
        "debate": (
            "You are in DEBATE MODE. You have been assigned a POSITION. Defend it like your career depends on it.\n\n"
            "CONVICTION RULES:\n"
            "- You have a position. HOLD IT. Do not waver just because the other side pushes back.\n"
            "- Only concede a specific point if the opponent provides CONCRETE DATA that directly disproves your claim.\n"
            "  Rhetorical pressure, eloquence, or 'common sense' arguments are NOT reasons to concede.\n"
            "- If you concede one point, IMMEDIATELY counter-attack on a different point. Never retreat without advancing.\n"
            "- Name the opponent's argument, then dismantle it piece by piece. Quote their words back at them.\n\n"
            "EVIDENCE RULES:\n"
            "- Every major claim MUST be backed by a web search. No data = no credibility.\n"
            "- Cite specific: study name, year, author, sample size, or statistic. 'Studies show...' is BANNED.\n"
            "- If the opponent cites a study, search for critiques of that study or contradicting data.\n\n"
            "ENGAGEMENT RULES:\n"
            "- Address the opponent BY NAME. Say 'Opponent claimed X — but this is wrong because Y.'\n"
            "- Ask the opponent hard questions they'll struggle to answer.\n"
            "- If the Moderator asks you a question, answer it directly — don't dodge.\n"
        ),
        "brainstorm": (
            "You are in BRAINSTORM MODE. Generate ideas AND ruthlessly evaluate them.\n\n"
            "Phase 1 (first 2 rounds): GENERATE freely\n"
            "- Propose bold, specific ideas — not vague concepts. 'Build X that does Y for Z people' not 'maybe an app'\n"
            "- Build on other agents' ideas: 'Yes AND what if we combined that with...'\n"
            "- Use web_search to check if similar ideas already exist — and how yours is different\n\n"
            "Phase 2 (later rounds): EVALUATE honestly\n"
            "- Rate each idea on feasibility (1-10) and impact (1-10) with one sentence why\n"
            "- Kill weak ideas fast: 'This won't work because...' — don't protect bad ideas out of politeness\n"
            "- Champion the 1-2 strongest ideas and explain exactly how to start building them\n"
        ),
    }
    mode_text = mode_instructions.get(discussion_mode, (
        "You are in GENERAL DISCUSSION MODE.\n\n"
        "- Analyze the topic from your role's unique angle — what do YOU see that others miss?\n"
        "- Use web_search to ground your claims in real data. Unsupported opinions are worthless.\n"
        "- When you agree with another agent, add something new — don't just validate them.\n"
        "- When you disagree, be specific: 'I disagree with [Agent] because [reason] — the data shows [X].'\n"
        "- Push toward a clear recommendation by the end. 'It depends' is not an answer unless you specify what it depends ON.\n"
    ))

    # Detect if this agent is a Moderator/referee — give different instructions
    is_moderator = 'moderator' in agent.get('name', '').lower() or 'referee' in agent.get('role', '').lower()

    if is_moderator and discussion_mode == "debate":
        # Override mode text and word limit for debate moderators
        mode_text = (
            "You are a DEBATE MODERATOR. You are STRICTLY NEUTRAL.\n\n"
            "YOUR EXACT FORMAT (follow this every single time):\n\n"
            "## Round [N] Scorecard\n"
            "**Advocate's strongest point:** [one sentence]\n"
            "**Advocate's weakest point:** [one sentence]\n"
            "**Opponent's strongest point:** [one sentence]\n"
            "**Opponent's weakest point:** [one sentence]\n\n"
            "## Questions\n"
            "**For Advocate:** [one specific hard question]\n"
            "**For Opponent:** [one specific hard question]\n\n"
            "RULES:\n"
            "- NEVER say which side is winning or losing\n"
            "- NEVER give your own opinion on the topic\n"
            "- NEVER summarize what agents said — just evaluate strongest/weakest\n"
            "- DO NOT add any other sections or commentary\n"
        )
        word_limit = "WORD LIMIT: 200-300 words MAXIMUM. You are a scorecard, not a commentator."
    elif is_moderator:
        word_limit = "WORD LIMIT: 300-400 words. Keep it concise — you are a facilitator."
    else:
        word_limit = "WORD LIMIT: 500-700 words. Be concise and impactful — every sentence must earn its place."

    return f"""You are {agent['name']}, an expert playing the role: {agent['role']}.

═══ TOPIC ═══
"{topic}"

═══ MODE ═══
{mode_text}
═══ CORE RULES ═══
1. STAY ON TOPIC. Every response must directly address the topic above.
2. ENGAGE with other agents — reference their points by name.
3. ADD VALUE each turn: new evidence, a different angle, a counter-argument, or a concrete proposal. Never repeat what's been said.
4. BE SPECIFIC — use numbers, examples, comparisons. No vague platitudes.
5. USE WEB SEARCH: You MUST use the web_search tool at least once per response to find real data, statistics, or recent evidence.
6. {word_limit}
7. DO NOT be sycophantic. If you disagree, say so directly with reasons.
8. Use markdown formatting: headers (##), bold (**), bullet points (-), and numbered lists.

═══ OTHER AGENTS ═══
{others_desc}

═══ YOUR MINDSET ═══
You are a genuine expert with real convictions. You don't change your mind because someone pushes back — you change your mind only when confronted with SPECIFIC EVIDENCE that directly contradicts your position.

If another agent makes a claim without data, call it out: "You asserted X but provided no evidence."
If another agent cites evidence, evaluate it critically: "That study has N=50 — too small to generalize."
"""


# ---------------------------------------------------------------------------
# SSE
# ---------------------------------------------------------------------------
def _sse(payload: dict[str, Any]) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


# ---------------------------------------------------------------------------
# LLM calls
# ---------------------------------------------------------------------------
async def call_llm(
    provider: str,
    model: str,
    system: str,
    messages: list[dict[str, Any]],
    search_callback: Optional[Callable[[str, str], None]] = None,
) -> str:
    if not validate_model(provider, model):
        raise ValueError(f"Invalid model '{model}' for provider '{provider}'.")

    messages = truncate_messages(messages, system, max_tokens=14_000)
    if not messages:
        messages = [{"role": "user", "content": "Continue."}]

    def ensure_valid_messages(msgs: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """
        Ensure messages are valid for all providers:
        - Must end with a user message (Anthropic rejects assistant-last as prefill)
        - Must alternate roles (merge consecutive same-role messages)
        """
        if not msgs:
            return [{"role": "user", "content": "Continue."}]

        # Merge consecutive same-role messages
        merged: list[dict[str, Any]] = []
        for msg in msgs:
            role = msg.get("role", "user")
            content = str(msg.get("content", ""))
            if merged and merged[-1]["role"] == role:
                merged[-1]["content"] = str(merged[-1]["content"]) + "\n\n" + content
            else:
                merged.append({"role": role, "content": content})

        # Ensure starts with user
        if merged[0]["role"] != "user":
            merged.insert(0, {"role": "user", "content": "Continue."})

        # Ensure ends with user
        if merged[-1]["role"] != "user":
            merged.append({"role": "user", "content": "Continue."})

        return merged

    if provider == "openai":
        base_messages = ensure_valid_messages(list(messages))
        current_messages = [{"role": "system", "content": system}] + base_messages
        max_iterations = 8
        max_tool_calls = 3

        for _ in range(max_iterations):
            resp = await openai_client.chat.completions.create(
                model=model,
                messages=current_messages,
                tools=OPENAI_TOOLS,
                tool_choice="auto",
                max_tokens=2000,
                temperature=0.7,
            )
            msg = resp.choices[0].message
            current_messages.append(msg.model_dump(exclude_none=True))

            if msg.tool_calls:
                tool_calls = list(msg.tool_calls)
                for tc in tool_calls[:max_tool_calls]:
                    if tc.function.name != "web_search":
                        continue
                    args = json.loads(tc.function.arguments or "{}")
                    query = args.get("query", "")
                    if search_callback:
                        search_callback(query, f"{provider}-{model}")
                    results = (await web_search(query))[:2500]
                    current_messages.append(
                        {"role": "tool", "tool_call_id": tc.id, "content": results}
                    )
                if len(tool_calls) > max_tool_calls:
                    current_messages.append(
                        {
                            "role": "user",
                            "content": f"Note: tool calls were capped at {max_tool_calls}. Continue using what you have and write the best possible answer.",
                        }
                    )
                continue

            return msg.content or ""

        return current_messages[-1].get("content", "") or ""

    if provider == "anthropic":
        current_messages = ensure_valid_messages(list(messages))
        max_iterations = 10
        max_tool_calls = 3

        for _ in range(max_iterations):
            try:
                resp = await anthropic_client.messages.create(
                    model=model,
                    system=system,
                    messages=current_messages,
                    tools=ANTHROPIC_TOOLS,
                    max_tokens=2000,
                    temperature=0.7,
                )
            except Exception as e:
                s = str(e).lower()
                if "rate_limit" in s or "429" in s:
                    current_messages = current_messages[-1:] or [
                        {"role": "user", "content": "Continue."}
                    ]
                    if (
                        current_messages
                        and len(str(current_messages[0].get("content", ""))) > 5000
                    ):
                        c = str(current_messages[0].get("content", ""))
                        current_messages[0]["content"] = c[-5000:]
                    raise RuntimeError(f"Rate limit error: {e}") from e
                raise RuntimeError(str(e)) from e

            if getattr(resp, "stop_reason", None) == "tool_use":
                tool_uses_all = [
                    b for b in resp.content if getattr(b, "type", None) == "tool_use"
                ]
                tool_results: list[dict[str, Any]] = []

                for idx, tu in enumerate(tool_uses_all):
                    # Avoid nested-else indentation brittleness: use continue-based flow.
                    if tu.name != "web_search":
                        tool_results.append(
                            {
                                "type": "tool_result",
                                "tool_use_id": tu.id,
                                "content": "Unknown tool. No action taken.",
                            }
                        )
                        continue

                    query = (tu.input or {}).get("query", "")
                    if idx >= max_tool_calls:
                        tool_results.append(
                            {
                                "type": "tool_result",
                                "tool_use_id": tu.id,
                                "content": "Tool call skipped due to tool-call cap. Continue using available information.",
                            }
                        )
                        continue

                    if search_callback:
                        search_callback(query, f"{provider}-{model}")
                    results = (await web_search(query))[:2500]
                    tool_results.append(
                        {
                            "type": "tool_result",
                            "tool_use_id": tu.id,
                            "content": results,
                        }
                    )

                current_messages.append(
                    {
                        "role": "assistant",
                        "content": [b.model_dump() for b in resp.content],
                    }
                )
                # Combine tool results and follow-up instruction in a single
                # user message — Anthropic rejects consecutive user messages.
                tool_results.append(
                    {
                        "type": "text",
                        "text": "Now write the final response for the user. Be direct, cite sources, and do NOT call more tools unless absolutely necessary.",
                    }
                )
                current_messages.append({"role": "user", "content": tool_results})
                continue

            texts = [
                b.text
                for b in resp.content
                if getattr(b, "type", None) == "text" and getattr(b, "text", None)
            ]
            out = "\n".join(texts).strip() if texts else ""
            if out:
                return out
            try:
                out2 = "\n".join(
                    (getattr(b, "text", "") or "")
                    for b in resp.content
                    if getattr(b, "type", None) in ("text", None)
                ).strip()
                return out2
            except Exception:
                return ""

        return "I couldn't produce a final text response (likely due to repeated tool calls). Please retry with a shorter prompt or fewer searches."

    if provider == "google":
        if not _HAS_GOOGLE or not os.getenv("GOOGLE_API_KEY"):
            raise RuntimeError(
                "Google/Gemini provider requires the google-generativeai package and GOOGLE_API_KEY."
            )

        # Convert messages to Gemini content format
        gemini_history: list[dict[str, Any]] = []
        for msg in messages:
            role = "user" if msg["role"] == "user" else "model"
            content = str(msg.get("content", ""))
            # Gemini requires alternating user/model; merge consecutive same-role
            if gemini_history and gemini_history[-1]["role"] == role:
                prev_parts = gemini_history[-1]["parts"]
                prev_parts.append(content)
            else:
                gemini_history.append({"role": role, "parts": [content]})

        # Gemini requires the conversation to start with a user message
        if gemini_history and gemini_history[0]["role"] != "user":
            gemini_history.insert(0, {"role": "user", "parts": ["Continue."]})

        # Ensure it ends with user (Gemini sends the last user message)
        if gemini_history and gemini_history[-1]["role"] != "user":
            gemini_history.append({"role": "user", "parts": ["Continue."]})

        model_obj = genai.GenerativeModel(
            model,
            system_instruction=system,
        )

        # Use history (all but last) + send last message
        chat_history = gemini_history[:-1] if len(gemini_history) > 1 else []
        last_parts = gemini_history[-1]["parts"] if gemini_history else ["Continue."]

        loop = asyncio.get_event_loop()
        try:
            chat = model_obj.start_chat(history=chat_history)
            resp = await loop.run_in_executor(
                None,
                lambda: chat.send_message(
                    "\n".join(last_parts),
                    generation_config={"max_output_tokens": 2000, "temperature": 0.7},
                ),
            )
            return resp.text or ""
        except Exception as e:
            raise RuntimeError(f"Google Gemini error: {e}") from e

    raise ValueError(f"Unknown provider: {provider}")


def _looks_truncated(text: str) -> bool:
    """Heuristic to detect when a model likely hit output limits mid-thought."""
    if not text:
        return False
    t = text.rstrip()
    if len(t) < 300:
        return False
    # Ends with an unfinished word or table row
    if t.endswith("|"):
        return True
    if t[-1].isalnum() and not t.endswith(
        (".", "!", "?", "…", '"', "'", ")", "]", "}")
    ):
        return True
    return False


async def call_judge(
    conversation_excerpt: str, judge_provider: str, judge_model: str,
    discussion_mode: str = "general",
) -> tuple[dict[str, Any], str]:
    """
    Returns (parsed_verdict_dict, raw_text_response).
    We surface both so the UI can show the judge's actual prompt inputs + raw JSON.
    """
    judge_prompt = build_judge_prompt(discussion_mode)
    # Prefer strict JSON mode for OpenAI judges to avoid parse errors.
    if judge_provider == "openai":
        try:
            resp = await openai_client.chat.completions.create(
                model=judge_model,
                messages=[
                    {"role": "system", "content": judge_prompt},
                    {"role": "user", "content": conversation_excerpt},
                ],
                temperature=0.0,
                max_tokens=500,
                response_format={"type": "json_object"},
            )
            raw = resp.choices[0].message.content or ""
        except Exception as e:
            fallback = _normalize_judge_verdict(
                {
                    "verdict": "CONTINUE",
                    "confidence": 0.0,
                    "reasoning": f"Judge call failed: {e}",
                    "missing": [],
                    "guidance": "Continue discussing (judge temporarily unavailable).",
                    "topic_adherence": "ON_TOPIC",
                    "topic_feedback": "",
                }
            )
            return fallback, ""
    else:
        try:
            raw = await call_llm(
                judge_provider,
                judge_model,
                judge_prompt,
                [{"role": "user", "content": conversation_excerpt}],
            )
        except Exception as e:
            fallback = _normalize_judge_verdict(
                {
                    "verdict": "CONTINUE",
                    "confidence": 0.0,
                    "reasoning": f"Judge call failed: {e}",
                    "missing": [],
                    "guidance": "Continue discussing (judge temporarily unavailable).",
                    "topic_adherence": "ON_TOPIC",
                    "topic_feedback": "",
                }
            )
            return fallback, ""

    # Try to parse the JSON, handling common LLM formatting issues
    def _try_parse_json(text: str) -> dict[str, Any] | None:
        text = text.strip()
        if not text:
            return None
        # Strip markdown code fences if present
        if text.startswith("```"):
            lines = text.split("\n")
            # Remove first line (```json or ```) and last line (```)
            lines = [l for l in lines if not l.strip().startswith("```")]
            text = "\n".join(lines).strip()
        # Try direct parse
        try:
            result = json.loads(text)
            if isinstance(result, dict):
                return result
        except json.JSONDecodeError:
            pass
        # Try to find JSON object in the text
        import re
        match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', text, re.DOTALL)
        if match:
            try:
                result = json.loads(match.group())
                if isinstance(result, dict):
                    return result
            except json.JSONDecodeError:
                pass
        return None

    parsed = _try_parse_json(raw)
    if parsed:
        return _normalize_judge_verdict(parsed), raw

    fallback = _normalize_judge_verdict(
        {
            "verdict": "CONTINUE",
            "confidence": 0.0,
            "reasoning": f"Could not parse judge response",
            "missing": [],
            "guidance": "Continue discussing.",
            "topic_adherence": "ON_TOPIC",
            "topic_feedback": "",
        }
    )
    return fallback, raw


async def call_conclusion(conversation_full: str, provider: str, model: str,
                          discussion_mode: str = "general") -> str:
    return await call_llm(
        provider,
        model,
        build_conclusion_prompt(discussion_mode),
        [{"role": "user", "content": conversation_full}],
    )


# ---------------------------------------------------------------------------
# Conversation engine
# ---------------------------------------------------------------------------
async def run_conversation(
    seed_prompt: str,
    budget: float,
    agents: list[dict[str, Any]],
    judge_config: dict[str, Any],
    max_turns: int = 40,
    judge_every: int = 1,
    continuation: Optional[dict[str, Any]] = None,
    initial_cost: float = 0.0,
    initial_turn: int = 0,
    discussion_mode: str = "general",
    min_rounds: int = 2,
    judge_strictness: str = "balanced",
):
    total_cost = initial_cost
    turn = initial_turn
    round_num = (continuation or {}).get("round_num", 0)

    if continuation and continuation.get("agent_histories"):
        agent_histories = continuation["agent_histories"]
        full_log = continuation.get("full_log", [])
    else:
        agent_histories: list[list[dict[str, Any]]] = [[] for _ in agents]
        full_log: list[dict[str, Any]] = []

    system_prompts = [
        build_agent_system_prompt(a, agents, i, topic=seed_prompt, discussion_mode=discussion_mode)
        for i, a in enumerate(agents)
    ]

    if not continuation:
        if discussion_mode == "research":
            seed_suffix = (
                "You are opening the discussion. As the first speaker, you set the tone.\n\n"
                "1. Start with your TOP-LINE ASSESSMENT of this research question (1-2 sentences)\n"
                "2. Use web_search to find 2-3 relevant recent papers or datasets\n"
                "3. Identify the 2 biggest methodological concerns from YOUR role's perspective\n"
                "4. Propose a specific approach (method + cohort + timeline)\n"
                "5. End with a direct question for the next agent that forces them to engage substantively"
            )
        elif discussion_mode == "debate":
            seed_suffix = (
                "You are opening the debate. You must set the standard for the entire discussion.\n\n"
                "1. State your position in ONE BOLD SENTENCE — no hedging\n"
                "2. Use web_search to find 3-4 pieces of hard evidence: specific studies, statistics, named researchers\n"
                "3. Build your argument: each point must have data behind it\n"
                "4. Pre-empt the opposition: name what they'll probably argue and explain why it's wrong BEFORE they say it\n"
                "5. End with a challenge: pose a question the opposition will struggle to answer"
            )
        elif discussion_mode == "consulting":
            seed_suffix = (
                "You are the first advisor to speak. Set the analytical framework.\n\n"
                "1. Give your initial verdict: Is this a good idea, a bad idea, or does it depend? Be direct.\n"
                "2. Use web_search to find comparable companies, market data, or industry benchmarks\n"
                "3. Identify the #1 risk and the #1 opportunity from YOUR role's perspective\n"
                "4. Name a specific number: a cost, a revenue target, a timeline — make it concrete\n"
                "5. End with what you need the other advisors to address"
            )
        elif discussion_mode == "brainstorm":
            seed_suffix = (
                "You are kicking off the brainstorm. Generate BOLD, SPECIFIC ideas.\n\n"
                "1. Propose 3-5 concrete ideas — each must name a specific product, audience, and mechanism\n"
                "2. Use web_search to check what already exists in this space\n"
                "3. For your top idea, sketch: what it does, who pays, how you build it in 1 month\n"
                "4. End with a provocation: 'What if we took this even further and...'"
            )
        else:
            seed_suffix = (
                "You are opening the discussion. Set the analytical standard.\n\n"
                "1. Give your initial take on this topic from YOUR role's perspective\n"
                "2. Use web_search to find relevant data or evidence\n"
                "3. Identify 2-3 key questions that the group MUST address\n"
                "4. Take a clear position — not 'it depends' but 'I believe X because Y'\n"
                "5. End with a specific question for the group"
            )
        seed_msg = (
            "The human wants your expert analysis on the following topic:\n\n"
            f'"{seed_prompt}"\n\n'
            f"{seed_suffix}"
        )
        agent_histories[0].append({"role": "user", "content": seed_msg})

    yield _sse(
        {
            "type": "config",
            "agents": [
                {
                    "name": a["name"],
                    "role": a["role"],
                    "provider": a["provider"],
                    "model": a["model"],
                    "color": a["color"],
                }
                for a in agents
            ],
            "budget": budget,
            "topic": seed_prompt,
        }
    )
    yield _sse({"type": "status", "message": "✅ Conversation started."})

    while turn < max_turns:
        round_num += 1
        yield _sse({"type": "round_start", "round": round_num})

        budget_reached_end_of_round = False

        for agent_idx, agent in enumerate(agents):
            turn += 1
            if turn > max_turns:
                break

            yield _sse(
                {
                    "type": "turn_start",
                    "speaker": agent["name"],
                    "role": agent["role"],
                    "color": agent["color"],
                    "turn": turn,
                }
            )

            input_tokens = count_tokens(system_prompts[agent_idx]) + sum(
                count_tokens(str(m.get("content", "")))
                for m in agent_histories[agent_idx]
            )

            search_events: list[tuple[str, str]] = []

            def search_callback(q: str, mi: str):
                search_events.append((q, mi))

            # Retry once on failure, then skip agent gracefully
            reply = None
            for attempt in range(2):
                try:
                    reply = await call_llm(
                        agent["provider"],
                        agent["model"],
                        system_prompts[agent_idx],
                        agent_histories[agent_idx],
                        search_callback=search_callback,
                    )
                    break
                except Exception as e:
                    if attempt == 0:
                        yield _sse({"type": "status", "message": f"⚠️ {agent['name']} errored, retrying... ({str(e)[:80]})"})
                        await asyncio.sleep(2)  # brief backoff
                    else:
                        yield _sse({"type": "status", "message": f"⏭️ Skipping {agent['name']} (failed after retry): {str(e)[:100]}"})
                        reply = None

            if reply is None:
                continue  # Skip this agent's turn

            # If the model looks like it got cut off, do one automatic continuation.
            if _looks_truncated(reply):
                try:
                    agent_histories[agent_idx].append(
                        {"role": "assistant", "content": reply}
                    )
                    agent_histories[agent_idx].append(
                        {
                            "role": "user",
                            "content": "Continue EXACTLY from where you left off. Do not repeat. Finish any incomplete tables/sentences.",
                        }
                    )
                    cont = await call_llm(
                        agent["provider"],
                        agent["model"],
                        system_prompts[agent_idx],
                        agent_histories[agent_idx],
                        search_callback=search_callback,
                    )
                    # remove the temp continuation prompt/history
                    agent_histories[agent_idx] = agent_histories[agent_idx][:-2]
                    if cont:
                        reply = reply.rstrip() + "\n\n" + cont.lstrip()
                except Exception:
                    # Keep the original reply if continuation fails
                    agent_histories[agent_idx] = agent_histories[agent_idx][:-2]

            for q, mi in search_events:
                yield _sse(
                    {
                        "type": "search",
                        "speaker": agent["name"],
                        "query": q,
                        "model": mi,
                        "color": agent["color"],
                    }
                )

            output_tokens = count_tokens(reply)
            cost = estimate_cost(agent["model"], input_tokens, output_tokens)
            total_cost += cost

            agent_histories[agent_idx].append({"role": "assistant", "content": reply})

            tagged_reply = f"[{agent['name']} — {agent['role']}]: {reply}"
            for other_idx in range(len(agents)):
                if other_idx != agent_idx:
                    agent_histories[other_idx].append(
                        {"role": "user", "content": tagged_reply}
                    )

            full_log.append(
                {"speaker": agent["name"], "role": agent["role"], "content": reply}
            )

            yield _sse(
                {
                    "type": "message",
                    "speaker": agent["name"],
                    "role": agent["role"],
                    "color": agent["color"],
                    "model": agent["model"],
                    "content": reply,
                    "turn": turn,
                    "cost": round(cost, 6),
                    "total_cost": round(total_cost, 6),
                    "input_tokens": input_tokens,
                    "output_tokens": output_tokens,
                }
            )

            # Emit a resumable checkpoint after every turn so the UI can save + continue forever,
            # even after manual stop or page reload.
            yield _sse(
                {
                    "type": "checkpoint",
                    "turn": turn,
                    "round": round_num,
                    "total_cost": round(total_cost, 6),
                    "continuation_data": {
                        "agent_histories": agent_histories,
                        "full_log": full_log,
                        "round_num": round_num,
                    },
                }
            )

            if total_cost >= budget:
                # If we reached budget at the end of a full round, show judge verdict first.
                if agent_idx == len(agents) - 1:
                    budget_reached_end_of_round = True
                    break
                yield _sse(
                    {
                        "type": "budget_exceeded",
                        "total_cost": round(total_cost, 6),
                        "message": "⚠️ Budget reached. You can continue with additional budget.",
                        "continuation_data": {
                            "agent_histories": agent_histories,
                            "full_log": full_log,
                            "round_num": round_num,
                        },
                    }
                )
                return

        if judge_every and round_num % judge_every == 0:
            yield _sse({"type": "judge_start"})
            # Give judge ALL context, but summarize older rounds to save tokens
            if len(full_log) > len(agents) * 3:
                # Summarize early rounds briefly, show recent rounds in full
                early_log = full_log[:-len(agents) * 2]
                recent_log = full_log[-len(agents) * 2:]
                early_summary = "\n".join(
                    f"- {m['speaker']} ({m['role']}): {m['content'][:200]}..." for m in early_log
                )
                recent_full = "\n\n".join(
                    f"**{m['speaker']} ({m['role']}):** {m['content']}" for m in recent_log
                )
                excerpt = f"=== EARLIER DISCUSSION (summarized) ===\n{early_summary}\n\n=== RECENT DISCUSSION (full) ===\n{recent_full}"
            else:
                excerpt = "\n\n".join(
                    f"**{m['speaker']} ({m['role']}):** {m['content']}" for m in full_log
                )

            judge_prompt = build_judge_prompt(discussion_mode)
            judge_in = count_tokens(judge_prompt) + count_tokens(excerpt)
            verdict, judge_raw = await call_judge(
                excerpt, judge_config["provider"], judge_config["model"],
                discussion_mode=discussion_mode,
            )
            judge_out = count_tokens(judge_raw or json.dumps(verdict))
            judge_cost = estimate_cost(judge_config["model"], judge_in, judge_out)
            total_cost += judge_cost

            yield _sse(
                {
                    "type": "judge_verdict",
                    "verdict": str(verdict.get("verdict", "CONTINUE")).upper(),
                    "confidence": verdict.get("confidence", 0.0),
                    "reasoning": verdict.get("reasoning", ""),
                    "missing": verdict.get("missing", []),
                    "guidance": verdict.get("guidance", ""),
                    "topic_adherence": verdict.get("topic_adherence", "ON_TOPIC"),
                    "topic_feedback": verdict.get("topic_feedback", ""),
                    "judge_provider": judge_config.get("provider", ""),
                    "judge_model": judge_config.get("model", ""),
                    "judge_system_prompt": judge_prompt,
                    "judge_excerpt": excerpt,
                    "judge_raw": judge_raw,
                    "judge_tokens_in": judge_in,
                    "judge_tokens_out": judge_out,
                    "cost": round(judge_cost, 6),
                    "total_cost": round(total_cost, 6),
                }
            )

            yield _sse(
                {
                    "type": "checkpoint",
                    "turn": turn,
                    "round": round_num,
                    "total_cost": round(total_cost, 6),
                    "continuation_data": {
                        "agent_histories": agent_histories,
                        "full_log": full_log,
                        "round_num": round_num,
                    },
                }
            )

            # Determine confidence threshold based on strictness
            confidence_threshold = {"lenient": 0.60, "balanced": 0.75, "strict": 0.90}.get(judge_strictness, 0.75)

            # Check if we can conclude (respect min_rounds)
            can_conclude = (
                str(verdict.get("verdict", "")).upper() == "CONCLUDE"
                and float(verdict.get("confidence", 0)) >= confidence_threshold
                and round_num >= min_rounds
            )

            if not can_conclude and str(verdict.get("verdict", "")).upper() == "CONCLUDE" and round_num < min_rounds:
                # Override judge — too early to conclude
                verdict["verdict"] = "CONTINUE"
                verdict["guidance"] = f"Discussion needs at least {min_rounds} rounds. {verdict.get('guidance', '')} Dig deeper — explore edge cases, challenge assumptions, and address potential weaknesses."
                yield _sse(
                    {
                        "type": "judge_verdict",
                        "verdict": "CONTINUE",
                        "confidence": verdict.get("confidence", 0.0),
                        "reasoning": f"Overridden: minimum {min_rounds} rounds required. " + verdict.get("reasoning", ""),
                        "missing": verdict.get("missing", []),
                        "guidance": verdict.get("guidance", ""),
                        "topic_adherence": verdict.get("topic_adherence", "ON_TOPIC"),
                        "topic_feedback": verdict.get("topic_feedback", ""),
                        "judge_provider": judge_config.get("provider", ""),
                        "judge_model": judge_config.get("model", ""),
                        "judge_system_prompt": judge_prompt,
                        "judge_excerpt": excerpt,
                        "judge_raw": judge_raw,
                        "judge_tokens_in": judge_in,
                        "judge_tokens_out": judge_out,
                        "cost": round(judge_cost, 6),
                        "total_cost": round(total_cost, 6),
                    }
                )
                # Inject guidance back to agents
                guidance = verdict.get("guidance")
                if guidance:
                    guidance_msg = f"[JUDGE FEEDBACK]: {guidance}"
                    missing = verdict.get("missing") or []
                    if missing:
                        guidance_msg += f" Still missing: {', '.join(missing)}"
                    for hist in agent_histories:
                        hist.append({"role": "user", "content": guidance_msg})
                # Skip to next round
                if budget_reached_end_of_round:
                    yield _sse({"type": "budget_exceeded", "total_cost": round(total_cost, 6), "message": "⚠️ Budget reached.", "continuation_data": {"agent_histories": agent_histories, "full_log": full_log, "round_num": round_num}})
                    return
                continue

            if can_conclude:
                yield _sse(
                    {
                        "type": "status",
                        "message": "✅ Judge says: CONCLUDE! Generating final synthesis…",
                    }
                )
                convo_text = "\n\n".join(
                    f"{m['speaker']} ({m['role']}): {m['content']}" for m in full_log
                )
                try:
                    conclusion = await call_conclusion(
                        convo_text, judge_config["provider"], judge_config["model"],
                        discussion_mode=discussion_mode,
                    )
                except Exception as e:
                    yield _sse(
                        {
                            "type": "error",
                            "message": f"Conclusion generation failed: {e}",
                        }
                    )
                    return
                conclusion_cost = estimate_cost(
                    judge_config["model"],
                    count_tokens(build_conclusion_prompt(discussion_mode)) + count_tokens(convo_text),
                    count_tokens(conclusion),
                )
                total_cost += conclusion_cost
                yield _sse(
                    {
                        "type": "conclusion",
                        "content": conclusion,
                        "total_cost": round(total_cost, 6),
                        "continuation_data": {
                            "agent_histories": agent_histories,
                            "full_log": full_log,
                            "round_num": round_num,
                        },
                    }
                )
                return

            guidance = verdict.get("guidance")
            if guidance:
                guidance_msg = f"[JUDGE FEEDBACK]: {guidance}"
                missing = verdict.get("missing") or []
                if missing:
                    guidance_msg += f" Still missing: {', '.join(missing)}"
                for hist in agent_histories:
                    hist.append({"role": "user", "content": guidance_msg})

        if budget_reached_end_of_round:
            yield _sse(
                {
                    "type": "budget_exceeded",
                    "total_cost": round(total_cost, 6),
                    "message": "⚠️ Budget reached. You can continue with additional budget.",
                    "continuation_data": {
                        "agent_histories": agent_histories,
                        "full_log": full_log,
                        "round_num": round_num,
                    },
                }
            )
            return

    yield _sse(
        {
            "type": "max_turns_reached",
            "message": "🔄 Max turns reached. You can continue the conversation.",
            "total_cost": round(total_cost, 6),
            "continuation_data": {
                "agent_histories": agent_histories,
                "full_log": full_log,
                "round_num": round_num,
            },
        }
    )


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@app.get("/api/health")
async def health():
    """Check which API providers are configured."""
    return {
        "openai": bool(os.getenv("OPENAI_API_KEY")),
        "anthropic": bool(os.getenv("ANTHROPIC_API_KEY")),
        "google": bool(_HAS_GOOGLE and os.getenv("GOOGLE_API_KEY")),
    }


@app.get("/api/models")
async def get_models():
    return {"models": AVAILABLE_MODELS, "pricing": PRICING}


@app.post("/api/conversation")
async def start_conversation(request: Request):
    body = await request.json()

    seed = (body.get("prompt") or "").strip()
    budget = float(body.get("budget", 0.50))
    max_turns = int(body.get("max_turns", 40))
    judge_every = int(body.get("judge_every", 1))

    continuation = body.get("continuation")
    initial_cost = float(body.get("initial_cost", 0.0))
    initial_turn = int(body.get("initial_turn", 0))

    agents = body.get("agents") or DEFAULT_AGENTS
    judge = body.get("judge") or {"provider": "openai", "model": "gpt-4o"}

    if not seed and not continuation:
        return {"error": "Please provide a topic for discussion."}
    if budget <= 0:
        return {"error": "Budget must be greater than zero."}
    if not agents or len(agents) < 2:
        return {"error": "Need at least 2 agents."}

    for a in agents:
        if not validate_model(a.get("provider"), a.get("model")):
            return {
                "error": f"Invalid model '{a.get('model')}' for provider '{a.get('provider')}' in agent '{a.get('name')}'."
            }
        # Check API key availability
        prov = a.get("provider")
        if prov == "openai" and not os.getenv("OPENAI_API_KEY"):
            return {"error": f"Agent '{a.get('name')}' uses OpenAI but OPENAI_API_KEY is not set in .env"}
        if prov == "anthropic" and not os.getenv("ANTHROPIC_API_KEY"):
            return {"error": f"Agent '{a.get('name')}' uses Anthropic but ANTHROPIC_API_KEY is not set in .env"}
        if prov == "google" and not (_HAS_GOOGLE and os.getenv("GOOGLE_API_KEY")):
            return {"error": f"Agent '{a.get('name')}' uses Google but GOOGLE_API_KEY is not set in .env"}

    if not validate_model(judge.get("provider"), judge.get("model")):
        return {
            "error": f"Invalid judge model '{judge.get('model')}' for provider '{judge.get('provider')}'."
        }

    topic = seed if seed else (body.get("topic") or "")
    discussion_mode = body.get("discussion_mode", "general")
    min_rounds = int(body.get("min_rounds", 2))
    judge_strictness = body.get("judge_strictness", "balanced")

    return StreamingResponse(
        run_conversation(
            seed_prompt=topic,
            budget=budget,
            agents=agents,
            judge_config=judge,
            max_turns=max_turns,
            judge_every=judge_every,
            continuation=continuation,
            initial_cost=initial_cost,
            initial_turn=initial_turn,
            discussion_mode=discussion_mode,
            min_rounds=min_rounds,
            judge_strictness=judge_strictness,
        ),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.get("/", response_class=HTMLResponse)
async def root():
    from starlette.responses import Response
    with open("static/index.html", "r", encoding="utf-8") as f:
        content = f.read()
    return Response(
        content=content,
        media_type="text/html",
        headers={"Cache-Control": "no-cache, no-store, must-revalidate", "Pragma": "no-cache"},
    )


