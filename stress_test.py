import asyncio
import time
from reflex_untangle_your_problem.generate import untangle

# A moderately long input prompt to simulate real user brain dumps
PROMPT = (
    "quarterly report is due friday and I still need to reconcile the budget "
    "numbers, review Tom's PR, and there's a contractor invoice sitting in my inbox "
    "that I need to approve before end of day so they get paid."
)

CONCURRENCY = 20

async def single_request(req_id: int):
    start = time.monotonic()
    try:
        menu = await untangle(PROMPT)
        duration = time.monotonic() - start
        return {"id": req_id, "success": True, "duration": duration, "items_count": len(menu.items)}
    except Exception as e:
        duration = time.monotonic() - start
        return {"id": req_id, "success": False, "duration": duration, "error": str(e)}

async def main():
    print(f"Starting stress test with {CONCURRENCY} concurrent requests to Cerebras Gemma-4-31b...")
    start_total = time.monotonic()
    
    tasks = [single_request(i) for i in range(CONCURRENCY)]
    results = await asyncio.gather(*tasks)
    
    total_duration = time.monotonic() - start_total
    
    successes = [r for r in results if r["success"]]
    failures = [r for r in results if not r["success"]]
    
    print("\n--- STRESS TEST RESULTS ---")
    print(f"Total time elapsed: {total_duration:.2f}s")
    print(f"Total requests: {CONCURRENCY}")
    print(f"Successful: {len(successes)}")
    print(f"Failed: {len(failures)}")
    
    if successes:
        avg_time = sum(r["duration"] for r in successes) / len(successes)
        max_time = max(r["duration"] for r in successes)
        min_time = min(r["duration"] for r in successes)
        print(f"\nResponse times (successful only):")
        print(f"Average: {avg_time:.2f}s")
        print(f"Min: {min_time:.2f}s")
        print(f"Max: {max_time:.2f}s")
        
    if failures:
        print("\nErrors encountered:")
        error_counts = {}
        for f in failures:
            err = f["error"]
            error_counts[err] = error_counts.get(err, 0) + 1
        for err, count in error_counts.items():
            print(f"- {count}x: {err}")

if __name__ == "__main__":
    asyncio.run(main())
