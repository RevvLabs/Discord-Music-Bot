"""
db_pool — the one asyncpg connection pool each bot process shares.

Runtime database access goes through here instead of asyncpg.connect(), so a
command borrows an already-open connection rather than opening (and tearing
down) a new one per call. The pool is created lazily on first use, inside the
process's event loop, and closed when the bot shuts down (launcher.main_worker).

Two ways to use it:

    async with db_pool.connection() as conn:    # preferred
        await conn.fetch(...)

    conn = await db_pool.acquire()              # when a block can't be
    try:                                        # restructured; release()
        ...                                     # MUST run, so keep it in
    finally:                                    # a finally
        await db_pool.release(conn)

The startup schema/migration modules in database/ and the owner backup
command still open their own one-off connections.
"""
from __future__ import annotations

import asyncio
import os
from contextlib import asynccontextmanager

import asyncpg

# Per process. Each cluster subprocess of each bot gets its own pool, so the
# total across processes is processes x _MAX_SIZE; keep it modest.
_MIN_SIZE = 2
_MAX_SIZE = 15
_COMMAND_TIMEOUT = 60

_pool: asyncpg.Pool | None = None
_lock = asyncio.Lock()


async def get_pool() -> asyncpg.Pool:
    """The shared pool, created on first call. Raises if DATABASE_URL is unset."""
    global _pool
    if _pool is None:
        async with _lock:
            if _pool is None:  # another task may have created it while we waited
                url = os.getenv("DATABASE_URL")
                if not url:
                    raise RuntimeError("DATABASE_URL environment variable is not set.")
                _pool = await asyncpg.create_pool(
                    url, min_size=_MIN_SIZE, max_size=_MAX_SIZE, command_timeout=_COMMAND_TIMEOUT,
                )
    return _pool


async def acquire() -> asyncpg.Connection:
    """Borrow a connection; pair every call with release() in a finally."""
    return await (await get_pool()).acquire()


async def release(conn: asyncpg.Connection) -> None:
    """Return a connection from acquire() to the pool."""
    if _pool is None:  # never happens for a conn from acquire(); don't create a pool for it
        await conn.close()
        return
    await _pool.release(conn)


@asynccontextmanager
async def connection():
    """Borrow a connection for the duration of an `async with` block."""
    async with (await get_pool()).acquire() as conn:
        yield conn


async def close_pool() -> None:
    """Close the pool (bot shutdown). Safe to call when it was never created."""
    global _pool
    if _pool is not None:
        # Keep _pool set while closing: close() waits for borrowed connections,
        # and their release() calls must find this same pool.
        await _pool.close()
        _pool = None
