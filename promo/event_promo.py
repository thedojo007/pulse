"""Event-to-Promo: turn upcoming local events into ready-to-post promotions for a small business.

Tavily finds what's happening near the business (events, games, festivals, weather).
Claude decides which events matter for THIS business and writes the promotions and posts.

Run:
    uv run promo/event_promo.py "Coffee shop in Midtown Detroit near Wayne State"
    uv run promo/event_promo.py "Coney Island diner in Corktown" --days 14
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import time

from anthropic import Anthropic
from dotenv import find_dotenv, load_dotenv
from rich.markdown import Markdown
from rich.markup import escape
from rich.panel import Panel
from tavily import TavilyClient

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / "quickstart"))
from claude import TOOLS, _print_tool_result, check_env, console, explain, run_tool  # noqa: E402

DEFAULT_MODEL = "claude-sonnet-5-5"
OUT_DIR = pathlib.Path(__file__).resolve().parent / "output"

SYSTEM = """Today is {today}. You are a local marketing strategist for small businesses in {city}.

Your job, in order:
1. RESEARCH with tavily_search (use time_range and local event sites): find concrete events in the next {days} days
   near the business: concerts, sports games, festivals, markets, university events, conventions, holiday happenings,
   plus weather that changes foot traffic. Use tavily_extract on the best 1-3 event listing pages to get exact
   dates, times and venues. Only keep events you found a source for. Never invent an event.
2. DECIDE which 3-5 events actually matter for THIS business (distance, audience overlap, timing).
3. WRITE the plan.

Output in this exact markdown structure:

## Events that matter
| Date | Event | Venue / distance | Why it matters for you | Source |
(one row per event, source is the URL)

## Promotions
For each top event: promotion name, the offer, timing (when to run it), and how staff mention it in store.

## Ready-to-post content
For each promotion: one Instagram caption with hashtags, and one Google Business Profile post (under 300 characters).

## This week's to-do
A short checklist the owner can do in under 30 minutes.
"""


def plan(business: str, *, city: str, days: int, model: str, max_turns: int = 8) -> str:
    client = Anthropic()
    tavily = TavilyClient()
    system = SYSTEM.format(today=time.strftime("%Y-%m-%d (%A)"), city=city, days=days)
    messages: list = [{"role": "user", "content": f"My business: {business}\nCity: {city}"}]

    started, tool_calls, answer = time.time(), 0, ""
    for turn in range(max_turns):
        use_tools = turn < max_turns - 1
        response = client.messages.create(
            model=model,
            max_tokens=8000,
            system=system,
            messages=messages,
            **({"tools": TOOLS} if use_tools else {}),
        )
        messages.append({"role": "assistant", "content": response.content})
        tool_uses = [b for b in response.content if b.type == "tool_use"]
        if not tool_uses:
            answer = "\n".join(b.text for b in response.content if b.type == "text").strip()
            break
        results = []
        for block in tool_uses:
            tool_calls += 1
            console.print(f"[cyan]→ {block.name}[/cyan] [dim]{escape(json.dumps(block.input))}[/dim]")
            result = run_tool(tavily, block.name, block.input)
            _print_tool_result(block.name, result)
            results.append({"type": "tool_result", "tool_use_id": block.id, "content": json.dumps(result)})
        messages.append({"role": "user", "content": results})

    console.print(
        Panel(
            Markdown(answer or "_No answer returned._"),
            title=f"Event-to-Promo · {business}",
            subtitle=f"{tool_calls} Tavily calls · {time.time() - started:.0f}s",
            border_style="green",
        )
    )
    return answer


def main() -> None:
    p = argparse.ArgumentParser(description="Turn upcoming local events into promotions for a small business.")
    p.add_argument("business", help='e.g. "Coffee shop in Midtown Detroit near Wayne State"')
    p.add_argument("--city", default="Detroit, MI")
    p.add_argument("--days", type=int, default=7, help="How many days ahead to look.")
    p.add_argument("--model", default=DEFAULT_MODEL)
    args = p.parse_args()

    load_dotenv(find_dotenv())
    check_env()
    try:
        answer = plan(args.business, city=args.city, days=args.days, model=args.model)
    except Exception as exc:
        message = explain(exc)
        if message is None:
            raise
        console.print(Panel(message, title="Something to fix", border_style="red"))
        sys.exit(1)

    OUT_DIR.mkdir(exist_ok=True)
    slug = "".join(c if c.isalnum() else "-" for c in args.business.lower())[:50].strip("-")
    out = OUT_DIR / f"{time.strftime('%Y%m%d-%H%M')}-{slug}.md"
    out.write_text(f"# Event-to-Promo: {args.business}\n\n{answer}\n", encoding="utf-8")
    console.print(f"[bold green]Saved:[/] {out}")


if __name__ == "__main__":
    main()
