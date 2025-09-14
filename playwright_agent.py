# playwright_agent.py - Browser Automation for Lead Generation
import asyncio
from pathlib import Path
from textwrap import dedent
from urllib.parse import urlparse

from agno.agent import Agent
from agno.models.anthropic import Claude
from agno.tools.mcp import MCPTools

# Example target for lead research - could be a company careers page, 
# team page, or LinkedIn company profile
TARGET_URL = "https://techcorp.com/team"

def make_prefix(url: str) -> str:
    p = urlparse(url)
    host = p.netloc.replace(".", "-").replace(":", "-")
    path = p.path.strip("/").replace("/", "-")
    return f"{host}{('-' + path) if path else ''}" or "site"

async def main():
    out = Path(__file__).parent / "lead_research_output"
    out.mkdir(parents=True, exist_ok=True)

    prefix = make_prefix(TARGET_URL)
    screenshot_name = f"{prefix}-screenshot.png"
    snapshot_name = f"{prefix}-state.zip"
    leads_data_name = f"{prefix}-leads.json"

    # Playwright MCP server with explicit artifact dir
    cmd = f'npx -y @playwright/mcp@latest --headless --output-dir "{out}"'
    async with MCPTools(command=cmd) as mcp_tools:
        agent = Agent(
            model=Claude(id="claude-sonnet-4-0"),
            tools=[mcp_tools],
            # Goal-oriented instructions for lead generation
            instructions=dedent("""\
                You are a lead generation specialist using browser automation.
                Your mission: autonomously extract professional contact information from web pages.
                
                For each page you visit:
                - Capture a full-page screenshot for verification
                - Save a state snapshot for reproducibility  
                - Extract all visible professional profiles/contacts
                - Look for: names, titles, companies, email patterns, LinkedIn profiles
                - Identify team pages, employee directories, "About Us" sections
                - Export structured lead data as JSON
                
                High-autonomy approach: You decide which elements to scrape, 
                how to navigate the page, and what data to prioritize.
                
                Focus on data that would be useful for B2B outreach and sales.
            """),
            markdown=True,
        )

        # High-level lead generation task
        await agent.aprint_response(
            dedent(f"""\
                Research leads and contacts from {TARGET_URL}.
                
                AUTONOMOUS GOALS:
                - Save a state snapshot as {snapshot_name}
                - Capture a full-page screenshot as {screenshot_name} 
                - Extract all professional contacts visible on the page
                - Save structured lead data as {leads_data_name}
                
                LEAD DATA TO EXTRACT:
                - Full names and job titles
                - Company names and departments  
                - Email addresses (or patterns to infer them)
                - LinkedIn profile links
                - Phone numbers if visible
                - Any other contact information
                
                OUTPUT FORMAT:
                Generate a JSON report with this structure:
                {{
                  "page_info": {{
                    "url": "{TARGET_URL}",
                    "title": "...",
                    "page_type": "team_page|about_us|directory|other"
                  }},
                  "leads_found": [
                    {{
                      "name": "John Smith",
                      "title": "Senior Developer", 
                      "company": "TechCorp",
                      "email": "john@techcorp.com",
                      "linkedin": "https://linkedin.com/in/johnsmith",
                      "confidence_score": 0.95
                    }}
                  ],
                  "extraction_summary": {{
                    "total_contacts": 5,
                    "high_confidence": 3,
                    "email_patterns_found": ["firstname@domain", "f.lastname@domain"],
                    "next_steps": "..."
                  }}
                }}
                
                Use your judgment to navigate the page and find the most valuable lead information.
            """),
            stream=True,
        )

if __name__ == "__main__":
    asyncio.run(main())
