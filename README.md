Lead Generation Agent (Single-Script Starter)
=============================================

A minimal, high-autonomy Agno agent that takes a high-level lead generation goal and autonomously searches the web, visits pages, extracts contact signals (emails/phones/LinkedIn), and saves a simple CSV/JSON lead list.

## Philosophy: High-Autonomy Agents

This workshop teaches you to build agents that work from **goals, not steps**. Instead of rigid workflows, you give high-level objectives like:

- *"Find iOS development leads for teams in San Francisco"*
- *"Research SaaS companies in the fintech space with 10-50 employees"*  
- *"Build a list of marketing directors at B2B companies that recently raised Series A"*

The agent autonomously decides which tools to use, what searches to run, and how to validate and enrich the data.

## Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Set your Anthropic key in `.env`:
   ```
   ANTHROPIC_API_KEY=your_key_here
   ```

## Workshop Components

### Single entrypoint: `main.py`
Defines a lean agent with a few working tools (HTTP fetch, team page discovery, contact extraction, Wayback snapshots, CSV/JSON save) plus Agno's DuckDuckGo search.

## Usage Examples

### Basic Lead Generation
```bash
python main.py "Find iOS development team leads in San Francisco"
```

## Tool Design Principles

Following the guidelines in `agents.txt`, each tool is designed to:

1. **Start from goals** - Tools accept what to achieve, not how to do it
2. **Stay lightweight** - Single-purpose, minimal parameters
3. **Be composable** - Mix and match for novel workflows  
4. **Return structured data** - Clean JSON for agent processing
5. **Surface raw errors** - Let agents handle failures intelligently

## Output

Inside a timestamped folder (e.g., `leads_find_ios_..._2025.../`):
- `leads.csv` — compact, ready-to-import table
- `leads_raw.json` — raw details and sources

## Workshop Flow

1. Run `main.py` with a high-level goal
2. Inspect outputs in the created folder
3. Extend by adding small, single-purpose tools

## Ethics & Compliance

- Use only publicly available information
- Respect robots.txt and site terms
- Attribute sources for each lead

## Next Steps

Add email verification, simple scoring, and CRM export as tiny tools. Keep tools single-purpose and composable.

---

*This template emphasizes autonomous agent design - give high-level goals and let the AI figure out the tactics.*