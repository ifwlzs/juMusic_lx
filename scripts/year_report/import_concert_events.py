"""Import a JSON list of concert events with Asia/Shanghai wall times."""

import argparse
import json
import os
import re
import sys
from contextlib import closing
from datetime import datetime
from pathlib import Path
from urllib.parse import unquote, urlparse

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_INPUT = BASE_DIR / 'data' / 'concert_events.json'
DDL_PATH = BASE_DIR / 'sql' / 'ods_jumusic_concert.sql'
TEXT_LIMITS = {'event_key': 100, 'event_name': 300, 'city': 100, 'venue': 300}
EVENT_STATUSES = ('attended', 'planned', 'cancelled')
LOCAL_DATETIME = re.compile(r'[0-9]{4}-[0-9]{2}-[0-9]{2}[T ][0-9]{2}:[0-9]{2}(?::[0-9]{2})?')

# Serialize imports through table creation, including the first run on an empty database.
LOCK_SQL = """
SET NOCOUNT ON;
DECLARE @lock_result int;
EXEC @lock_result = sys.sp_getapplock
    @Resource = N'dbo.ods_jumusic_concert.import',
    @LockMode = 'Exclusive', @LockOwner = 'Transaction', @LockTimeout = 10000;
IF @lock_result < 0
    THROW 50001, 'Could not acquire the concert import lock.', 1;
"""

UPSERT_SQL = """
UPDATE dbo.ods_jumusic_concert WITH (UPDLOCK, HOLDLOCK)
SET event_datetime = %(event_datetime)s,
    event_name = %(event_name)s,
    city = %(city)s,
    venue = %(venue)s,
    event_status = %(event_status)s,
    etl_updated_at = SYSDATETIME()
WHERE event_key = %(event_key)s;

IF @@ROWCOUNT = 0
BEGIN
    INSERT INTO dbo.ods_jumusic_concert (event_key, event_datetime, event_name, city, venue, event_status)
    VALUES (%(event_key)s, %(event_datetime)s, %(event_name)s, %(city)s, %(venue)s, %(event_status)s);
    SELECT 1 AS inserted;
END
ELSE
    SELECT 0 AS inserted;
"""


def load_events(path: Path) -> list[dict[str, str]]:
    payload = json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(payload, list):
        raise ValueError('input must be a JSON array of concert events')

    events = []
    seen_keys = set()
    for index, row in enumerate(payload, start=1):
        if not isinstance(row, dict):
            raise ValueError(f'row {index}: expected an object')
        event = {}
        for field, limit in TEXT_LIMITS.items():
            value = row.get(field)
            if not isinstance(value, str) or not value.strip() or '\0' in value:
                raise ValueError(f'row {index}: {field} must be a nonempty string without NUL characters')
            if field == 'event_key':
                value = value.strip()
            try:
                size = len(value.encode('utf-16-le')) // 2
            except UnicodeEncodeError:
                raise ValueError(f'row {index}: {field} contains invalid Unicode') from None
            if size > limit:
                raise ValueError(f'row {index}: {field} exceeds {limit} UTF-16 code units')
            event[field] = value

        event_key = event['event_key']
        if event_key in seen_keys:
            raise ValueError(f'row {index}: duplicate event_key {event_key!r}')
        seen_keys.add(event_key)

        local_time = row.get('event_datetime')
        if not isinstance(local_time, str) or not LOCAL_DATETIME.fullmatch(local_time):
            raise ValueError(f'row {index}: event_datetime must be a local YYYY-MM-DD HH:MM time')
        try:
            event['event_datetime'] = datetime.fromisoformat(local_time).isoformat(timespec='seconds')
        except ValueError:
            raise ValueError(f'row {index}: event_datetime is not a valid date and time') from None

        status = row.get('event_status')
        if status not in EVENT_STATUSES:
            raise ValueError(f'row {index}: event_status must be attended, planned, or cancelled')
        event['event_status'] = status
        events.append(event)
    return events


def load_db_config(db_url: str | None) -> dict:
    url = db_url or os.environ.get('JUMUSIC_DB_URL')
    if url:
        try:
            parsed = urlparse(url)
            port = parsed.port
        except ValueError:
            raise ValueError('invalid SQL Server URL or port') from None
        if parsed.scheme not in ('mssql+pymssql', 'pymssql'):
            raise ValueError('database URL scheme must be mssql+pymssql or pymssql')
        config = {
            'server': parsed.hostname,
            'user': unquote(parsed.username or ''),
            'password': unquote(parsed.password or ''),
            'database': unquote(parsed.path.lstrip('/')),
        }
        if not all(config.values()):
            raise ValueError('database URL must include server, user, password, and database')
        port = 1433 if port is None else port
    else:
        config = {
            'server': os.environ.get('JUMUSIC_DB_SERVER'),
            'user': os.environ.get('JUMUSIC_DB_USER'),
            'password': os.environ.get('JUMUSIC_DB_PASSWORD'),
            'database': os.environ.get('JUMUSIC_DB_NAME') or os.environ.get('JUMUSIC_DB_DATABASE'),
        }
        if not all(config.values()):
            raise ValueError('set --db-url, JUMUSIC_DB_URL, or JUMUSIC_DB_SERVER/USER/PASSWORD/NAME')
        try:
            port = int(os.environ.get('JUMUSIC_DB_PORT', '1433'))
        except ValueError:
            raise ValueError('JUMUSIC_DB_PORT must be an integer') from None
    if not 1 <= port <= 65535:
        raise ValueError('database port must be between 1 and 65535')
    return {**config, 'port': port}


def import_events(events: list[dict[str, str]], db_config: dict) -> dict[str, int]:
    try:
        import pymssql
    except ImportError:
        raise RuntimeError('pymssql is required to connect to SQL Server') from None

    ddl = DDL_PATH.read_text(encoding='utf-8-sig')
    inserted = 0
    try:
        with closing(pymssql.connect(**db_config, charset='utf8', tds_version='7.0', autocommit=False)) as conn:
            try:
                with closing(conn.cursor()) as cursor:
                    cursor.execute(LOCK_SQL)
                    cursor.execute(ddl)
                    for event in events:
                        cursor.execute(UPSERT_SQL, event)
                        inserted += cursor.fetchone()[0]
                conn.commit()
            except Exception:
                conn.rollback()
                raise
    except pymssql.Error as exc:
        raise RuntimeError(f'SQL Server import failed: {exc}') from exc
    return {'inserted': inserted, 'updated': len(events) - inserted}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=DEFAULT_INPUT, help='path to the concert events JSON file')
    parser.add_argument('--db-url', help='SQL Server URL (mssql+pymssql:// or pymssql://)')
    parser.add_argument('--dry-run', action='store_true', help='validate the input without connecting to SQL Server')
    args = parser.parse_args()

    try:
        events = load_events(args.input)
        summary = {'input': str(args.input), 'validated': len(events)}
        if args.dry_run:
            summary['dry_run'] = True
        else:
            summary.update(import_events(events, load_db_config(args.db_url)))
    except (OSError, ValueError, RuntimeError) as exc:
        print(f'Concert import failed: {exc}', file=sys.stderr)
        return 1
    print(json.dumps(summary, ensure_ascii=False))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
