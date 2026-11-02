"""Reserve one of the app's fifty daily real-AI attempts before any AI work."""
import psycopg

from quantic.config import database_parameters

RESERVE_SQL = """
INSERT INTO app.daily_ai_usage AS counter (usage_date, messages)
VALUES ((statement_timestamp() AT TIME ZONE 'America/Los_Angeles')::date, 1)
ON CONFLICT (usage_date) DO UPDATE SET messages = counter.messages + 1
WHERE counter.messages < 50
RETURNING messages
"""


async def reserve_message():
    async with await psycopg.AsyncConnection.connect(**database_parameters()) as connection:
        cursor = await connection.execute(RESERVE_SQL)
        reserved = await cursor.fetchone() is not None
    return reserved
