import asyncio
from datetime import date
from data.fetcher import fetch_all_sources
from data.storage import save_opportunities


def start_scheduler(interval_hours: int = 1):
    """Start a background task that periodically fetches and stores upcoming opportunities.

    The task runs for the lifetime of the FastAPI application. It is started from
    ``main.startup_event`` and does not block the event loop.
    """
    async def periodic_fetch():
        while True:
            try:
                data = await fetch_all_sources()
                # Keep only upcoming opportunities (deadline >= today)
                upcoming = []
                today = date.today()
                for opp in data:
                    try:
                        deadline_date = date.fromisoformat(opp["deadline"])
                    except Exception:
                        upcoming.append(opp)
                        continue
                    if deadline_date >= today:
                        upcoming.append(opp)
                save_opportunities(upcoming)
                print(f"[scheduler] Fetched and saved {len(upcoming)} upcoming opportunities.")
            except Exception as e:
                print(f"[scheduler] Error during fetch: {e}")
            await asyncio.sleep(interval_hours * 3600)
    # Schedule the coroutine as a background task
    asyncio.create_task(periodic_fetch())
