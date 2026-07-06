import httpx
import asyncio
import json

async def run_tests():
    print("Verifying Pipeline...")
    
    # Check System Status
    print("\n--- System Status ---")
    async with httpx.AsyncClient(timeout=30) as client:
        try:
            resp = await client.get("http://localhost:8000/api/v1/system/status")
            print(json.dumps(resp.json(), indent=2))
        except Exception as e:
            print(f"Failed to get system status: {e}")
            
    # Run Full Pipeline
    print("\n--- Full Pipeline Execution ---")
    print("This may take a few minutes as it executes the entire discovery, parsing, and AI workflow...")
    async with httpx.AsyncClient(timeout=300) as client:
        try:
            resp = await client.post("http://localhost:8000/api/v1/test/full-pipeline")
            print(json.dumps(resp.json(), indent=2))
        except Exception as e:
            print(f"Failed to execute pipeline: {e}")

if __name__ == "__main__":
    asyncio.run(run_tests())
