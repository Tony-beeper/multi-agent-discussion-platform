# Prompt: Improve AI Talk — Multi-Agent Discussion Platform

## What This App Is

AI Talk is a web app where multiple AI models (GPT-4o, Claude, Gemini) autonomously discuss any topic the user provides. Users configure AI "agents" with different roles (Devil's Advocate, Researcher, Strategist, etc.), set a budget, and the agents debate in rounds. A Judge AI evaluates each round and decides when to conclude. The app produces a structured final synthesis.

## Architecture

- **Backend**: `main.py` — Python FastAPI, ~1200 lines. Streams SSE events. Calls OpenAI, Anthropic, Google APIs. Supports web search via DuckDuckGo. Tracks cost per token.
- **Frontend**: `static/index.html` — Single-file SPA, ~1600 lines. Vanilla JS, no framework. Dark theme. Two tabs: Setup (configure agents/topic/budget) and Conversation (live chat display).
- **No database** — conversations save to browser localStorage
- **Discussion modes**: General, Research, Consulting, Debate, Brainstorm — each injects different behavior into agent system prompts

## Current Flow

1. User enters topic + configures agents + picks mode + sets budget
2. POST `/api/conversation` starts SSE stream
3. Backend loops: each agent speaks per round → broadcast message → after N rounds, Judge evaluates → if CONCLUDE with confidence ≥ 0.75, generate conclusion → stream ends
4. Frontend renders messages with markdown, shows typing indicators, tracks cost in real-time dashboard
5. Conversations auto-save to localStorage with checkpoint data for resume

## What Needs Improvement — Prioritized

### HIGH PRIORITY (Core experience)

1. **Research Mode needs to be MUCH better for academic use cases**
   - The app should be excellent for researchers like biomedical scientists who want to:
     - Discuss research directions (e.g., "longitudinal proteomics vs cross-sectional subtyping — which to prioritize?")
     - Evaluate methodological approaches (e.g., "Should we use BINN for pathway analysis or stick with traditional enrichment?")
     - Plan study designs (e.g., "Design a replication strategy using MESA, ARIC, and UK Biobank cohorts")
     - Debate paper framing and journal targeting (e.g., "Nature Metabolism vs Nature Cardiovascular Research for an obesity proteomics paper")
     - Brainstorm analysis pipelines (e.g., "How to integrate EHR + LLM for biological age prediction")
   - Add research-specific preset agents: "Biostatistician", "Methods Expert", "Clinical Collaborator", "Reviewer #2 (critical peer reviewer)", "PI Advisor"
   - Research mode agents should know how to discuss: study design, statistical power, replication strategies, cohort selection, confounders, effect sizes, publication strategy
   - The conclusion for research topics should output: study design recommendation, analysis plan, key hypotheses to test, potential pitfalls, timeline estimate

2. **Streaming reliability** — Long discussions (>$1 budget, 10+ rounds) sometimes crash with `ChunkedEncodingError: Response ended prematurely`. Need:
   - Server-side timeout handling on LLM API calls (some calls take 60+ seconds for opus models)
   - Client-side automatic reconnection when stream drops
   - Ensure checkpoint data is always preserved so user can resume seamlessly
   - Add a "retry last turn" button when an error occurs mid-discussion

3. **Judge AI is still too eager to conclude** — Even with improved prompts, judge sometimes says CONCLUDE after just 2 rounds when the discussion is shallow. Need:
   - Minimum round requirement before CONCLUDE is allowed (e.g., at least 2 full rounds minimum)
   - Judge should see the full conversation, not just recent turns (already partially fixed but could be better)
   - Add a "force continue" button so users can override the judge and keep the discussion going
   - Consider letting the user configure judge strictness (lenient / balanced / strict)

4. **Better markdown rendering for agent messages** — Tables render but are basic. Need:
   - Proper table styling with alternating row colors
   - Blockquote support (> prefix)
   - Nested list support (indented bullets)
   - Link rendering (make URLs clickable)
   - Better code block syntax highlighting (even basic keyword coloring)

### MEDIUM PRIORITY (Polish & UX)

5. **Export functionality** — Users need to export the full discussion:
   - "Copy to Clipboard" button that copies the entire discussion as formatted markdown
   - "Download as PDF" or "Download as Markdown" button
   - Include the conclusion, all agent messages, judge verdicts, and cost summary

6. **Better agent configuration UX**
   - Drag-to-reorder agents (speaking order matters)
   - Agent templates: "Research Team" (PI, Biostatistician, Reviewer), "Business Advisory" (VC, Operator, CFO), "Technical Review" (Architect, Security, QA)
   - Show estimated cost per agent per round based on their model selection
   - Warn if user picks expensive models (e.g., Claude Opus) with a high budget

7. **Topic templates / examples** — Pre-built topic templates users can click to auto-fill:
   - Research: "Should we use [X] or [Y] methodology for [Z] study?"
   - Business: "Evaluate [idea] as a startup with $[X] runway"
   - Debate: "Is [controversial topic] net positive or negative?"
   - Each template should also auto-configure appropriate agents and mode

8. **Mobile responsiveness** — The app works on mobile but the agent cards and mode selector are cramped. Need proper mobile layout.

### LOWER PRIORITY (Nice to have)

9. **Real-time token counter** — Show a running token count per agent during the discussion, not just at the end of each turn

10. **Conversation branching** — Let users "fork" a discussion from any point, trying a different direction while keeping the original

11. **Shareable conversations** — Generate a shareable link (could be a simple JSON export/import for now)

12. **Dark/light theme toggle** — Currently dark-only

## Technical Constraints

- Keep it as a single `main.py` backend + single `index.html` frontend — no build tools, no npm, no frameworks
- Must work with just `pip install -r requirements.txt && python -m uvicorn main:app`
- API keys are in `.env` file (OPENAI_API_KEY, ANTHROPIC_API_KEY, GOOGLE_API_KEY optional)
- Budget tracking must be accurate — users are paying real money for API calls
- SSE streaming must not buffer — messages should appear in real-time

## What "Done" Looks Like

The app should be demo-ready for showing how Claude Code can build a useful multi-agent tool. A researcher should be able to:
1. Open the app
2. Pick "Research" mode
3. Paste their research question or paste meeting notes
4. Add relevant agents (or use a preset team)
5. Set $2 budget
6. Watch 3-4 rounds of genuinely useful, fact-based discussion
7. Get a structured conclusion they can actually act on
8. Export the whole thing as markdown

The discussion quality should be noticeably better than just asking a single AI model the same question — the multi-agent debate should surface disagreements, challenge weak assumptions, and produce more nuanced conclusions.
