# Event-to-Promo (Track 2 · Main Street)

**The problem:** Detroit's small businesses miss out on foot traffic from nearby events (Lions and Red Wings games, concerts, markets, campus events, holiday happenings) because nobody has time to track them, and nobody has a system for turning them into promotions.

**What it does:** You describe a business in one line. You get back a sourced list of events happening near it in the next week, the 3–5 events that matter for that business, a promotion for each one, and posts ready to publish on Instagram and Google Business Profile.

## How it works

| Step | Tool | What happens |
|---|---|---|
| 1. Find | **Tavily search** (`time_range`, advanced depth) | Live search for upcoming local events, games and weather |
| 2. Verify | **Tavily extract** | Reads the event listing pages to confirm dates, times and venues. Only events with a source are kept |
| 3. Decide | **Claude** (`claude-sonnet-5-5`) | Picks the events that fit this business's location and audience |
| 4. Write | **Claude** | Writes the promotions, posts and a 30-minute to-do list |

Every event in the output links to its source URL, so nothing is made up.

## Run it

```bash
uv sync
cp .env.example .env   # add ANTHROPIC_API_KEY and TAVILY_API_KEY
uv run promo/event_promo.py "Coffee shop in Midtown Detroit near Wayne State"
uv run promo/event_promo.py "Coney Island diner in Corktown" --days 14
```

Each run also saves the result as markdown in `promo/output/`.

## What's next

Run it weekly for each business, post through the Google Business Profile API, and add a review-reply helper that uses the same local context.
