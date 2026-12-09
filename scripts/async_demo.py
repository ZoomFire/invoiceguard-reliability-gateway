"""Show event-loop interleaving versus blocking; this is not a benchmark."""

import asyncio
import time


async def simulated_network_wait(name: str) -> None:
    print(f"{name}: start")
    await asyncio.sleep(0.05)  # Stand-in for non-blocking I/O waiting.
    print(f"{name}: finished")


async def blocking_operation(name: str) -> None:
    print(f"{name}: start")
    time.sleep(0.05)  # Blocks the event-loop thread; never do this in async request code.
    print(f"{name}: finished")


async def main() -> None:
    print("Non-blocking tasks:")
    await asyncio.gather(simulated_network_wait("A"), simulated_network_wait("B"))
    print("Blocking tasks in async functions:")
    await asyncio.gather(blocking_operation("A"), blocking_operation("B"))


if __name__ == "__main__":
    asyncio.run(main())
