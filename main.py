"""
Lead Generation Agent (Single Script)

Give a high-level goal and the agent autonomously searches, visits pages,
extracts contacts, and saves a simple lead list. Designed for clarity and
as a minimal Agno demo.

Example goals:
- "Find iOS development team leads in San Francisco"
- "List marketing directors at B2B SaaS startups in NYC"
"""

from agno.agent import Agent
from agno.models.anthropic import Claude
from agno.tools.duckduckgo import DuckDuckGoTools
from agno.tools import tool

import os
import re
import csv
import sys
import json
import time
import requests
from bs4 import BeautifulSoup
from datetime import datetime
from urllib.parse import urlparse, urljoin
from dotenv import load_dotenv

load_dotenv()


# --------------------------- Minimal Working Tools ---------------------------

@tool(name="http_get", description="Fetch a URL and return html. Args: url (str)")
def http_get(url: str, timeout: int = 15) -> dict:
    try:
        headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X) AppleWebKit/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        }
        resp = requests.get(url, headers=headers, timeout=timeout, allow_redirects=True)
        return {
            "url": url,
            "status_code": resp.status_code,
            "final_url": str(resp.url),
            "html": resp.text,
        }
    except Exception as e:
        return {"error": f"http_get failed: {e}", "url": url}


@tool(name="discover_team_pages", description="Guess likely team/about/careers URLs from a root URL.")
def discover_team_pages(root: str) -> dict:
    try:
        if not root.startswith("http"):
            root = f"https://{root.strip('/')}"
        parsed = urlparse(root)
        base = f"{parsed.scheme}://{parsed.netloc}"
        candidates = [
            base + path for path in [
                "/team", "/about", "/about-us", "/company", "/people",
                "/leadership", "/careers", "/jobs", "/our-team"
            ]
        ]
        found = []
        for url in candidates:
            try:
                r = requests.head(url, timeout=8, allow_redirects=True)
                if str(r.status_code).startswith("2") or str(r.status_code).startswith("3"):
                    found.append(url)
            except Exception:
                continue
        return {"root": root, "candidates": candidates, "found": found}
    except Exception as e:
        return {"error": f"discover_team_pages failed: {e}", "root": root}


@tool(name="extract_contacts", description="Extract emails, phones, and LinkedIn links from HTML.")
def extract_contacts(html: str, base_url: str = "") -> dict:
    try:
        soup = BeautifulSoup(html or "", "lxml")
        text = soup.get_text(" ", strip=True)

        # Basic patterns
        email_re = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
        phone_re = re.compile(r"(?:(?:\+?\d{1,3})?[\s.-]?)?(?:\(\d{3}\)|\d{3})[\s.-]?\d{3}[\s.-]?\d{4}")

        emails = sorted(set(email_re.findall(text)))
        phones = sorted(set(phone_re.findall(text)))

        # LinkedIn profile/company links
        linkedin = []
        for a in soup.find_all("a", href=True):
            href = a["href"].strip()
            if "linkedin.com" in href:
                linkedin.append(href)
        linkedin = sorted(set(linkedin))

        return {
            "emails": emails,
            "phones": phones,
            "linkedin": linkedin,
            "base_url": base_url,
            "counts": {"emails": len(emails), "phones": len(phones), "linkedin": len(linkedin)},
        }
    except Exception as e:
        return {"error": f"extract_contacts failed: {e}"}


@tool(name="wayback_snapshots", description="List Wayback snapshots for a URL. Args: url (str), limit (int)")
def wayback_snapshots(url: str, limit: int = 10) -> dict:
    try:
        params = {
            "url": url,
            "output": "json",
            "limit": int(limit),
            "fl": "timestamp,original,statuscode,mimetype,digest,length",
        }
        r = requests.get("https://web.archive.org/cdx/search/cdx", params=params, timeout=15)
        r.raise_for_status()
        data = r.json() if r.headers.get("content-type", "").startswith("application/json") else []
        # data often includes header row; normalize into list of dicts
        results = []
        if isinstance(data, list):
            if data and isinstance(data[0], list):
                fields = ["timestamp", "original", "statuscode", "mimetype", "digest", "length"]
                for row in data:
                    if isinstance(row, list):
                        entry = {fields[i]: row[i] if i < len(row) else None for i in range(len(fields))}
                        results.append(entry)
        return {"count": len(results), "results": results}
    except Exception as e:
        return {"error": f"wayback_snapshots failed: {e}", "url": url}


@tool(name="save_csv", description="Save a list of dicts to CSV in OUTPUT_FOLDER. Args: rows (list), filename (str)")
def save_csv(rows: list, filename: str = "leads.csv") -> dict:
    try:
        output_folder = os.environ.get("OUTPUT_FOLDER", "./lead_output")
        os.makedirs(output_folder, exist_ok=True)
        path = os.path.join(output_folder, filename)
        if not rows:
            with open(path, "w", newline="", encoding="utf-8") as f:
                f.write("")
            return {"path": path, "rows": 0}
        # Collect all keys
        fieldnames = set()
        for r in rows:
            fieldnames.update(r.keys())
        fieldnames = list(sorted(fieldnames))
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(rows)
        return {"path": path, "rows": len(rows)}
    except Exception as e:
        return {"error": f"save_csv failed: {e}"}


@tool(name="save_json", description="Save data to JSON in OUTPUT_FOLDER. Args: data (any), filename (str)")
def save_json(data, filename: str = "leads.json") -> dict:
    try:
        output_folder = os.environ.get("OUTPUT_FOLDER", "./lead_output")
        os.makedirs(output_folder, exist_ok=True)
        path = os.path.join(output_folder, filename)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return {"path": path, "ok": True}
    except Exception as e:
        return {"error": f"save_json failed: {e}"}


# ------------------------------- Entry Point --------------------------------

def create_output_folder(goal_description: str) -> str:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_goal = "".join(c for c in goal_description[:60] if c.isalnum() or c in (" ", "-", "_")).rstrip()
    safe_goal = safe_goal.replace(" ", "_")
    folder_name = f"leads_{safe_goal}_{timestamp}"
    os.makedirs(folder_name, exist_ok=True)
    return folder_name


def main():
    if len(sys.argv) < 2:
        print("Usage: python3 main.py '<lead generation goal>'")
        print("Example: python3 main.py 'Find iOS development leads in San Francisco'")
        sys.exit(1)

    goal = " ".join(sys.argv[1:]).strip()
    output_folder = create_output_folder(goal)

    print(f"🎯 Goal: {goal}")
    print(f"📁 Output folder: {output_folder}")
    print("🤖 Running autonomous lead generation...\n")

    os.environ["OUTPUT_FOLDER"] = output_folder

    agent = Agent(
        model=Claude(id="claude-sonnet-4-0"),
        tools=[
            DuckDuckGoTools(),     # web search
            http_get,              # fetch pages
            discover_team_pages,   # find likely team/about pages
            extract_contacts,      # parse contacts
            wayback_snapshots,     # optional historical context
            save_csv,              # write outputs
            save_json,             # write outputs
        ],
        instructions=f"""
You are a lean, high-autonomy lead generation agent.

Goal: {goal}
Output folder: {output_folder}

Behavior:
- Work from the goal, not prescribed steps.
- Use search to find relevant company/team/profile pages.
- Fetch pages and extract useful contact signals (emails, phones, LinkedIn links).
- When possible, identify team/about pages and extract contacts there.
- Keep outputs small, structured, and useful for outreach.

Deliverables (MANDATORY):
- Save a concise CSV of leads as 'leads.csv' using save_csv([...]). Each row should include whatever fields you have, e.g. name (if inferred), email, phone, page_url, source.
- Save a JSON file 'leads_raw.json' with any extra details you collected using save_json(...).

Notes:
- Prefer publicly visible info. Do not log into sites.
- If a page blocks you, move on.
- Be explicit about the source URL for each lead entry.
        """,
        markdown=True,
    )

    try:
        agent.print_response(goal, stream=True)
        print("\n✅ Done. Check the output folder for leads.csv and leads_raw.json")
    except Exception as e:
        print(f"❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()