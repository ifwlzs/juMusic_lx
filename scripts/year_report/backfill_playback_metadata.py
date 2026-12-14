"""将年报中可核实的缺失标签持久化到播放 ODS，保留原始快照。"""

from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path

if __package__:
    from . import year_report_contract_builder as report
else:
    import year_report_contract_builder as report


FIELDS = report.PLAYBACK_METADATA_FIELDS


def plan_changes(history, library, corrections, year):
    """只回填目标年度播放中快照和派生字段都缺失的值。"""
    resolved = report._resolve_playback_metadata(history, library, corrections, for_storage=True)
    changes = []
    summary = {
        'year': year,
        'rows_checked': 0,
        'updates': dict.fromkeys(FIELDS, 0),
        'remaining_missing': dict.fromkeys(FIELDS, 0),
    }
    for row, enriched in zip(history, resolved, strict=True):
        if row['year'] != year:
            continue
        summary['rows_checked'] += 1
        after = {}
        for field, display in FIELDS.items():
            if report._playback_metadata_value(row, field):
                continue
            value = enriched.get(display)
            # ODS 的 song_* 是 nvarchar(500)，不得截断或写入文件名兜底。
            if not value or len(value.encode('utf-16-le')) > 2 * 500:
                summary['remaining_missing'][field] += 1
                continue
            after[f'song_{field}'] = value
            summary['updates'][field] += 1
        if after:
            changes.append({
                'id': int(row['ods_id']),
                'before': {f'song_{field}': row.get(f'{field}_fallback') for field in FIELDS},
                'after': after,
            })
    summary['rows_to_update'] = len(changes)
    return changes, summary


def apply_changes(conn, changes, backup, year):
    """先独占写入回滚所需的旧值，再按主键和旧值保护整体提交。"""
    backup_json = json.dumps({'year': year, 'table': 'dbo.ods_jumusic_play_history', 'changes': changes},
                             ensure_ascii=False, indent=2)
    backup.parent.mkdir(parents=True, exist_ok=True)
    with backup.open('x', encoding='utf-8') as handle:
        handle.write(backup_json + '\n')

    columns = tuple(f'song_{field}' for field in FIELDS)
    groups = defaultdict(list)
    for change in changes:
        groups[tuple(column for column in columns if column in change['after'])].append(change)
    predicates = ' AND '.join(
        f'(CONVERT(varbinary(1000), target.{column}) = CONVERT(varbinary(1000), source.old_{column}) '
        f'OR (target.{column} IS NULL AND source.old_{column} IS NULL))'
        for column in columns
    )
    try:
        with conn.cursor() as cursor:
            for updates, group in groups.items():
                assignments = ', '.join(f'{column} = source.new_{column}' for column in updates)
                aliases = ', '.join(('ods_id', *(f'old_{c}' for c in columns), *(f'new_{c}' for c in updates)))
                value_row = '(%s, ' + ', '.join(['CONVERT(nvarchar(500), %s)'] * (len(columns) + len(updates))) + ')'
                # 同一组只更新实际缺值的列，每 100 行一次往返，所有组在同一事务内。
                for start in range(0, len(group), 100):
                    batch = group[start:start + 100]
                    values = ', '.join([value_row] * len(batch))
                    params = tuple(value for change in batch for value in (
                        change['id'], *(change['before'][column] for column in columns),
                        *(change['after'][column] for column in updates),
                    ))
                    cursor.execute(
                        f'UPDATE target SET {assignments} FROM dbo.ods_jumusic_play_history AS target '
                        f'JOIN (VALUES {values}) AS source ({aliases}) ON target.id = source.ods_id '
                        f'WHERE {predicates}',
                        params,
                    )
                    if cursor.rowcount != len(batch):
                        raise RuntimeError(f"从 ODS 播放行 {batch[0]['id']} 开始的分批有变化，整批取消。请重新预览。")
        conn.commit()
    except BaseException:
        conn.rollback()
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--year', type=int, required=True)
    parser.add_argument('--metadata-corrections', type=Path, help='已经核实的本地补录 JSON')
    parser.add_argument('--apply', action='store_true', help='写入 ODS；默认只预览')
    args = parser.parse_args(argv)
    corrections = report._load_metadata_corrections(args.metadata_corrections) if args.metadata_corrections else []
    conn = report._connect_db(report._load_db_config())
    try:
        with conn.cursor(as_dict=True) as cursor:
            history = report._query_play_history_rows(cursor, args.year)
            library = report._query_library_track_rows(cursor)
        changes, summary = plan_changes(history, library, corrections, args.year)
        print(json.dumps(summary, ensure_ascii=False), flush=True)
        if args.apply and changes:
            stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
            backup = Path(__file__).resolve().parents[2] / 'tmp' / 'year-report' / f'ods-playback-backup-{args.year}-{stamp}.json'
            apply_changes(conn, changes, backup, args.year)
            print(f'已写入 {len(changes)} 行；旧值备份：{backup}', flush=True)
    finally:
        conn.close()


if __name__ == '__main__':
    main()
