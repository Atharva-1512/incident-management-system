import asyncio
import aiohttp
import random
from datetime import datetime
import time
import sys

API_URL = "http://localhost:8000/signals"

components = ["web-server", "db-server", "api-gateway", "cache", "load-balancer"]
severities = ["P0", "P1", "P2"]
errors = [
    "Connection timeout",
    "High CPU usage",
    "Memory leak",
    "Disk full",
    "Network error"
]

failure_scenarios = {
    "db_outage": {
        "description": "Simulate database outage with P0 burst",
        "component": "db-server",
        "severity": "P0",
        "error": "Database connection failed",
        "burst": 80,
        "duration": 20
    },
    "cache_failure": {
        "description": "Simulate cache failure with P2 spike",
        "component": "cache",
        "severity": "P2",
        "error": "Cache miss rate high",
        "burst": 50,
        "duration": 20
    },
    "api_degradation": {
        "description": "Simulate API degradation with mixed severity traffic",
        "components": ["api-gateway", "web-server"],
        "severities": ["P1", "P0"],
        "errors": ["High latency", "Timeout"],
        "rate": 20,
        "duration": 30
    }
}

async def send_signal(session, component, severity, error):
    payload = {
        "component_id": component,
        "timestamp": datetime.now().isoformat(),
        "error_message": error,
        "severity": severity
    }
    try:
        async with session.post(API_URL, json=payload) as response:
            if response.status == 200:
                print(f"Sent {severity} signal for {component}")
            else:
                print(f"Dropped signal {component}: {response.status}")
    except Exception as e:
        print(f"Transport error for {component}: {e}")

async def simulate_random(rate_per_second: int = 10):
    async with aiohttp.ClientSession() as session:
        while True:
            tasks = []
            for _ in range(rate_per_second):
                component = random.choice(components)
                severity = random.choice(severities)
                error = random.choice(errors)
                tasks.append(send_signal(session, component, severity, error))
            await asyncio.gather(*tasks)
            await asyncio.sleep(1)

async def simulate_burst(scenario: str, duration: int = None):
    config = failure_scenarios.get(scenario)
    if not config:
        raise ValueError(f"Unknown scenario: {scenario}")
    duration = duration or config.get("duration", 30)
    async with aiohttp.ClientSession() as session:
        start_time = time.time()
        while time.time() - start_time < duration:
            tasks = []
            if scenario == "api_degradation":
                for _ in range(config["rate"]):
                    component = random.choice(config["components"])
                    severity = random.choice(config["severities"])
                    error = random.choice(config["errors"])
                    tasks.append(send_signal(session, component, severity, error))
            else:
                for _ in range(config["burst"]):
                    tasks.append(send_signal(session, config["component"], config["severity"], config["error"]))
            await asyncio.gather(*tasks)
            await asyncio.sleep(1)

def print_usage():
    print("Usage: python signal_generator.py [mode] [options]")
    print("Modes:")
    print("  random [rate]       - send random signals at rate per second")
    print("  burst [scenario]    - run failure scenario burst (db_outage, cache_failure, api_degradation)")

if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] == "random":
        rate = int(sys.argv[2]) if len(sys.argv) > 2 else 10
        asyncio.run(simulate_random(rate))
    elif sys.argv[1] == "burst":
        scenario = sys.argv[2] if len(sys.argv) > 2 else "db_outage"
        duration = int(sys.argv[3]) if len(sys.argv) > 3 else None
        asyncio.run(simulate_burst(scenario, duration))
    else:
        print_usage()