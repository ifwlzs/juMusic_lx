from decimal import Decimal
from pathlib import Path
from unittest.mock import MagicMock
import sys

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'scripts' / 'year_report'))
import backfill_playback_metadata as metadata


def test_only_fills_missing_data_for_target_year_and_never_persists_file_name():
    rows = [
        {'ods_id': 1, 'year': 2026, 'track_id': 'song.mp3', 'song_file_name': 'song.mp3',
         'track_title': 'media_library_webdav_123_abc', 'title_fallback': '',
         'artist_display': '未知歌手', 'artist_fallback': '可信歌手', 'album_fallback': 'unknown'},
        {'ods_id': 2, 'year': 2025, 'track_id': 'SONG.MP3', 'album_display': '已有专辑'},
        {'ods_id': 3, 'year': 2026, 'track_id': 'other.mp3', 'song_file_name': 'other.mp3'},
    ]
    changes, summary = metadata.plan_changes(rows, [], [], 2026)
    assert changes == [{'id': 1, 'before': {'song_title': '', 'song_artist': '可信歌手', 'song_album': 'unknown'},
                        'after': {'song_album': '已有专辑'}}]
    assert summary['updates'] == {'title': 0, 'artist': 0, 'album': 1}
    assert summary['remaining_missing'] == {'title': 2, 'artist': 1, 'album': 1}


def test_no_title_only_join_or_conflicting_or_duplicate_file_identity():
    rows = [
        {'ods_id': 1, 'year': 2026, 'track_id': 'same-name.mp3', 'track_title': '同名'},
        {'ods_id': 2, 'year': 2026, 'track_id': 'a.mp3', 'track_title': '同名'},
        {'ods_id': 3, 'year': 2025, 'track_id': 'a.mp3', 'artist_display': '歌手甲'},
        {'ods_id': 4, 'year': 2026, 'track_id': 'emby-track:123', 'track_title': '同名'},
    ]
    library = [
        {'track_id': 'same-name.mp3', 'artist_display': '歌手甲'},
        {'track_id': 'Same-Name.mp3', 'artist_display': '歌手甲'},
        {'track_id': 'a.mp3', 'artist_display': '歌手乙'},
    ]
    assert metadata.plan_changes(rows, library, [], 2026)[0] == []


def test_verified_correction_is_idempotent_and_retains_original_snapshot():
    snapshot = {'ods_id': Decimal('1'), 'year': 2026, 'track_id': 'file.mp3',
                'track_title': 'media_library_webdav_123_abc', 'title_fallback': ''}
    verified = [{'track_id': 'file.mp3', 'track_title': '真标题'}]
    changes, _ = metadata.plan_changes([snapshot], [], verified, 2026)
    assert changes[0]['after'] == {'song_title': '真标题'}
    assert type(changes[0]['id']) is int
    after = dict(snapshot, title_fallback=changes[0]['after']['song_title'])
    assert after['track_title'] == snapshot['track_title']
    assert metadata.plan_changes([after], [], [], 2026)[0] == []


def test_conflicting_update_rolls_back_the_batch(tmp_path):
    conn = MagicMock()
    cursor = conn.cursor.return_value.__enter__.return_value
    cursor.rowcount = 0
    change = {'id': 1, 'before': {'song_title': '', 'song_artist': '保留', 'song_album': None},
              'after': {'song_title': '真标题'}}
    backup = tmp_path / 'backup.json'
    with pytest.raises(RuntimeError, match='1'):
        metadata.apply_changes(conn, [change], backup, 2026)
    sql, params = cursor.execute.call_args.args
    assert 'title_snapshot' not in sql and 'SET song_title = source.new_song_title' in sql
    assert params == (1, '', '保留', None, '真标题')
    assert backup.exists()
    conn.commit.assert_not_called()
    conn.rollback.assert_called_once()


def test_updates_same_field_set_in_one_sql_statement_and_commits_once(tmp_path):
    conn = MagicMock()
    cursor = conn.cursor.return_value.__enter__.return_value
    cursor.rowcount = 2
    changes = [
        {'id': id_, 'before': {'song_title': '保留', 'song_artist': None, 'song_album': ''},
         'after': {'song_album': album}}
        for id_, album in [(1, '专辑一'), (2, '专辑二')]
    ]
    metadata.apply_changes(conn, changes, tmp_path / 'backup.json', 2026)
    cursor.execute.assert_called_once()
    sql, params = cursor.execute.call_args.args
    assert 'SET song_album = source.new_song_album' in sql
    assert 'SET song_title' not in sql
    assert 'target.song_artist IS NULL AND source.old_song_artist IS NULL' in sql
    assert params == (1, '保留', None, '', '专辑一', 2, '保留', None, '', '专辑二')
    conn.commit.assert_called_once()
    conn.rollback.assert_not_called()
