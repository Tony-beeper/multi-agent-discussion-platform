# AI Talk — Multi-Agent Discussion Platform

### Multiple AI models debate, challenge assumptions, and reach structured conclusions on any topic.

**AI Talk** creates a panel of AI experts (GPT-4o, Claude, Gemini) that *argue with each other* about your question. Unlike asking one AI for advice, multiple AIs with different roles challenge each other's reasoning, cite real evidence via web search, and produce conclusions tested by genuine intellectual friction.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python 3.12](https://img.shields.io/badge/Python-3.12-green.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-teal.svg)](https://fastapi.tiangolo.com)
[![Docker](https://img.shields.io/badge/Docker-Ready-blue.svg)](Dockerfile)

---

## Screenshots

### Setup — One-Click Demos
> Pick any demo topic and watch AI agents debate in real-time. Each demo pre-configures the right team, mode, and budget.

```
┌─────────────────────────────────────────────────────┐
│  🚀 One-Click Demos                                │
│                                                      │
│  ┌──────────────┐  ┌──────────────┐  ┌────────────┐│
│  │ 😊 Are most  │  │ 🎓 Is a     │  │ 🏠 Remote  ││
│  │ people happy?│  │ degree worth │  │ vs office? ││
│  │ Debate       │  │ it? Debate   │  │ Debate     ││
│  └──────────────┘  └──────────────┘  └────────────┘│
│  ┌──────────────┐  ┌──────────────┐  ┌────────────┐│
│  │ 🤖 Will AI   │  │ 💵 Money =  │  │ 💰 Quit    ││
│  │ replace jobs?│  │ happiness?   │  │ for startup││
│  │ Debate       │  │ Debate       │  │ Consulting ││
│  └──────────────┘  └──────────────┘  └────────────┘│
│  ┌──────────────┐  ┌──────────────┐                 │
│  │ 💡 Side      │  │ 🔬 Proteo-  │                 │
│  │ project ideas│  │ mics study   │                 │
│  │ Brainstorm   │  │ Research     │                 │
│  └──────────────┘  └──────────────┘                 │
│                                                      │
│  ☐ ⚡ Fast mode  (cheaper models ~$0.20/demo)       │
└─────────────────────────────────────────────────────┘
```

### Live Discussion — Agents Debating
> Each agent searches the web for evidence, cites specific studies, and directly challenges the other agents' arguments by name.

```
┌─────────────────────────────────────────────────────┐
│ 🎯 Topic: Is a college degree still worth it?       │
│                                                      │
│ ┌─────────────────────────┐  ┌─────────────────────┐│
│ │ Total Cost    │ Turns   │  │ Elapsed   │         ││
│ │ $0.31         │ 12      │  │ 3:35      │         ││
│ │ of $0.80      │ Round 4 │  │ completed │         ││
│ └─────────────────────────┘  └─────────────────────┘│
│ ════════════════════════════════════════════════════ │
│                                                      │
│  🟢 Advocate (gpt-4o)                               │
│  ┌──────────────────────────────────────────────┐   │
│  │ ## Position: A college degree IS worth it     │   │
│  │                                                │   │
│  │ 🔍 Searched: "college earnings premium 2025"  │   │
│  │                                                │   │
│  │ The lifetime earnings premium exceeds $1.2M    │   │
│  │ for bachelor's holders (Georgetown CEW, 2024). │   │
│  │ Opponent's claim about selection bias ignores  │   │
│  │ the Zimmerman 2014 regression discontinuity... │   │
│  └──────────────────────────────────────────────┘   │
│                                                      │
│  🔴 Opponent (claude-sonnet-4-6)                    │
│  ┌──────────────────────────────────────────────┐   │
│  │ ## The $1.2M Premium Is a Statistical Mirage  │   │
│  │                                                │   │
│  │ 🔍 Searched: "selection bias college earnings" │   │
│  │ 🔍 Searched: "bootcamp vs degree salary 2025" │   │
│  │                                                │   │
│  │ Advocate cited Georgetown — but that study     │   │
│  │ does NOT control for pre-college ability.      │   │
│  │ The causal premium shrinks 30-50% once you...  │   │
│  └──────────────────────────────────────────────┘   │
│                                                      │
│  🟡 Moderator (gpt-4o) — 192 words                 │
│  ┌──────────────────────────────────────────────┐   │
│  │ ## Round 2 Scorecard                          │   │
│  │ Advocate's strongest: Georgetown earnings data│   │
│  │ Advocate's weakest: No causal evidence cited  │   │
│  │ Opponent's strongest: Selection bias critique  │   │
│  │ Opponent's weakest: Trades data is anecdotal  │   │
│  │                                                │   │
│  │ Question for Advocate: Can you find a causal  │   │
│  │ study that controls for pre-college ability?   │   │
│  │ Question for Opponent: What about licensed     │   │
│  │ professions where a degree IS required?        │   │
│  └──────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────┘
```

### Structured Conclusion
> The Judge AI determines when the debate has peaked. A tailored conclusion synthesizes both sides with evidence.

```
┌─────────────────────────────────────────────────────┐
│ ════ gradient bar ══════════════════════════════════ │
│                                                      │
│ 🎯 Final Conclusion                   [📋 Copy]     │
│                                        [🔊 Read]     │
│                                                      │
│ ## Verdict                                           │
│ The strongest position is that a college degree is   │
│ NOT universally worth it in 2025. The value depends  │
│ heavily on field, institution, and individual...     │
│                                                      │
│ ## Strongest Arguments For                           │
│ 1. Lifetime earnings premium ($1.2M, Georgetown)     │
│ 2. Required for licensed professions (medicine, law) │
│                                                      │
│ ## Strongest Arguments Against                       │
│ • Selection bias inflates the premium by 30-50%      │
│ • 41% of graduates are underemployed (NY Fed)        │
│ • Trades outperforming when debt is factored in      │
│                                                      │
│ ## Where Both Sides Agreed                           │
│ Degree is essential for licensed professions.        │
│ Entry-level white-collar roles face real disruption. │
│                                                      │
│ ## Nuanced Takeaway                                  │
│ The right question isn't "is college worth it?" but  │
│ "is THIS degree, at THIS school, for THIS person?"   │
│                                                      │
│ ─────────────────────────────────────────────────── │
│ 📊 4 rounds · 12 turns · 65,000 tokens · $0.32      │
└─────────────────────────────────────────────────────┘
```

---

## How It Works

```
1. Pick a topic     →  Paste any question, or click a one-click demo
2. Choose agents    →  Load a preset team or build your own panel
3. They debate      →  Agents argue autonomously, search the web, cite evidence
4. Judge evaluates  →  Smart judge scores evidence quality, engagement, freshness
5. Get conclusion   →  Structured recommendation with dissenting views
```

### Why Not Just Use ChatGPT?

A single AI tends to agree with you (sycophancy). Here, different AIs with **opposing roles** argue with each other — the Advocate cites a study, the Opponent searches for critiques of that study, and the Moderator holds both accountable. The result is conclusions tested by real intellectual friction.

---

## Features

### 🚀 8 One-Click Demos

| Demo | Mode | What Happens |
|------|------|-------------|
| 😊 Are most people happy? | Debate | 3 agents argue with Gallup data and WHO statistics |
| 🎓 Is a college degree worth it? | Debate | Earnings premium vs debt, selection bias, alternatives |
| 🏠 Remote vs office work? | Debate | Productivity data, mental health, career impact |
| 🤖 Will AI replace most jobs? | Debate | Automation timelines, historical parallels, policy |
| 💵 Does money = happiness? | Debate | Kahneman vs Killingsworth, hedonic treadmill |
| 💰 Quit my job for a startup? | Consulting | VC, Operator, Devil's Advocate, CFO analyze the decision |
| 💡 Side project ideas | Brainstorm | Visionary, Builder, Critic generate and evaluate ideas |
| 🔬 Proteomics study design | Research | Domain Expert, Biostatistician, Reviewer #2, PI Advisor |

### 🧠 5 Discussion Modes

| Mode | Agents Do | Conclusion Format |
|------|-----------|-------------------|
| ⚔️ **Debate** | Take opposing positions, cite evidence, attack each other's arguments | Verdict + strongest for/against + nuanced takeaway |
| 🔬 **Research** | Reference methods (LASSO, Cox PH), cohorts (MESA, UK Biobank), challenge study design | Recommended approach + stats + timeline + target journal |
| 📊 **Consulting** | Evaluate feasibility, model unit economics, find kill scenarios | Executive summary + actions + risks + numbers |
| 💡 **Brainstorm** | Generate bold ideas, then ruthlessly evaluate feasibility (1-10 ratings) | Top ideas ranked with build plans |
| 💬 **General** | Balanced multi-perspective analysis | Bottom line + findings + disagreements + next steps |

### ⚖️ Smart Judge AI

- **Quality scoring**: Evidence (0-10), Engagement (0-10), Freshness (0-10)
- **Sycophancy detection**: Flags "I agree with everything" and position changes without new data
- **Mode-aware**: Won't conclude research until stats are discussed; knows when debates peak
- **Repetition detection**: Concludes when agents start going in circles

### 🛡️ Anti-Sycophancy System

Agents are prompted to:
- **Hold positions firmly** — only concede with specific counter-evidence
- **Call out unsupported claims**: *"You asserted X but provided no evidence"*
- **Attack by name**: *"Opponent claimed X — but this is wrong because Y"*
- **Never say** "I see your point" — instead find the specific flaw

### 🔍 Real-Time Web Search

Every agent uses web search to:
- Find current statistics, studies, and data
- Verify or debunk other agents' claims
- Search for critiques of cited research
- Compare against existing competitors/products

### 🎨 UI & Export

- **Light/dark theme** with smooth transitions
- **Export** as Markdown (.md) or standalone HTML (.html)
- **Voice readout** of conclusions (Web Speech API)
- **Discussion replay** for presentations
- **Conversation save/resume** via localStorage
- **Real-time cost tracking** per turn and per agent
- **Keyboard shortcuts**: ⌘+Enter (start), ⌘+E (export), ⌘+D (theme), Esc (stop)

---

## Preset Agent Teams

### 🔬 Research Team
| Agent | Role | Personality |
|-------|------|-------------|
| **Researcher** | Domain Expert | 200+ publications, cites specific cohorts and papers |
| **Biostatistician** | Statistical Conscience | "What is your DAG? What is your power calculation?" |
| **Reviewer #2** | Tough Peer Reviewer | 60% reject rate. Challenges novelty and clinical relevance |
| **PI Advisor** | Strategic Thinker | "What is THE STORY? Which journal? Who are the reviewers?" |

### 📊 Business Advisory
| Agent | Role | Personality |
|-------|------|-------------|
| **VC Partner** | Investment Evaluator | "Seen 1000 pitches, funded 20. SKEPTICAL by default." |
| **Operator** | Execution Expert | "How do you get your first 10 customers?" |
| **Devil's Advocate** | Failure Finder | "ONLY job is to find reasons this will FAIL" |
| **CFO** | Numbers Person | "Every claim needs a dollar figure. Show the math." |

### ⚔️ Debate Panel
| Agent | Role | Personality |
|-------|------|-------------|
| **Advocate** | Argues FOR | Trial lawyer — never concedes without airtight counter-data |
| **Opponent** | Argues AGAINST | Cross-examining attorney — dismantles claims point by point |
| **Moderator** | Neutral Referee | Strict scorecard format, never takes sides |

---

## Architecture

```
┌──────────────────────────────────────────────────┐
│  Browser (static/index.html)                     │
│  Vanilla JS · No framework · Light/Dark theme    │
│  SSE streaming ← ── ── ── ── ── ── ── ── ── ┐   │
└──────────────────────┬───────────────────────────┘
                       │ POST /api/conversation
                       ▼
┌──────────────────────────────────────────────────┐
│  FastAPI Backend (main.py)                       │
│                                                   │
│  ┌─────────┐  ┌──────────┐  ┌─────────┐         │
│  │ OpenAI  │  │Anthropic │  │ Google  │         │
│  │ GPT-4o  │  │ Claude   │  │ Gemini  │         │
│  └────┬────┘  └────┬─────┘  └────┬────┘         │
│       └─────────────┼─────────────┘              │
│                     ▼                             │
│        ┌────────────────────────┐                │
│        │  Judge AI              │                │
│        │  Evidence:  8/10       │                │
│        │  Engagement: 7/10     │ → CONCLUDE      │
│        │  Freshness:  4/10     │                │
│        └───────────┬────────────┘                │
│                    ▼                              │
│        ┌────────────────────────┐                │
│        │  Conclusion Synthesis  │                │
│        └────────────────────────┘                │
└──────────────────────────────────────────────────┘
```

---

## Quick Start

### Docker (recommended)

```bash
git clone https://github.com/Tony-beeper/ai-council.git
cd ai-council

cp env.example .env
# Edit .env — add your API keys

docker compose up -d
# Open http://localhost:8000
```

### Local Python

```bash
git clone https://github.com/Tony-beeper/ai-council.git
cd ai-council

pip install -r requirements.txt
cp env.example .env
# Edit .env — add your API keys

uvicorn main:app --host 0.0.0.0 --port 8000 --reload
# Open http://localhost:8000
```

### API Keys

| Provider | Required? | Get Key |
|----------|-----------|---------|
| OpenAI | Yes | [platform.openai.com/api-keys](https://platform.openai.com/api-keys) |
| Anthropic | Recommended | [console.anthropic.com](https://console.anthropic.com/) |
| Google | Optional | [aistudio.google.com/apikey](https://aistudio.google.com/apikey) |

---

## Cost Guide

| Mode | Agents | Models | Typical Cost | Duration |
|------|--------|--------|-------------|----------|
| Debate (fast) | 3 | gpt-4o-mini | ~$0.02 | 2-3 min |
| Debate (full) | 3 | gpt-4o + claude | ~$0.30-0.50 | 3-5 min |
| Consulting | 4 | gpt-4o + claude | ~$0.40-0.80 | 4-6 min |
| Research | 4 | gpt-4o + claude | ~$0.50-1.50 | 5-8 min |

Toggle **⚡ Fast Mode** for ~5x cheaper demos.

---

## Project Structure

```
ai-council/
├── main.py              # FastAPI backend — LLM orchestration, SSE, judge
├── static/
│   └── index.html       # Frontend — vanilla JS, single file
├── .env                 # API keys (not committed)
├── env.example          # Template for .env
├── requirements.txt     # Python deps
├── Dockerfile           # Production container
├── docker-compose.yml   # Docker orchestration
└── README.md
```

## Tech Stack

**Backend**: Python 3.12 · FastAPI · uvicorn
**Frontend**: Vanilla JS · Single HTML file · No build tools
**AI**: OpenAI SDK · Anthropic SDK · Google GenerativeAI
**Search**: DuckDuckGo (ddgs) / SerpAPI
**Deploy**: Docker

---

## License

MIT
