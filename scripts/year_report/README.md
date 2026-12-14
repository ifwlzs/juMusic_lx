# 年报演出记录

复制 `data/concert_events.example.json` 为 `data/concert_events.json` 并填入个人记录。个人清单只保存在本地。`event_key` 是每场演出的固定 ID。更改时间、地点或参加状态时保留它，重新导入即可更新。时间使用演出当地时间，格式 `YYYY-MM-DD HH:mm`。状态为 `attended`、`planned` 或 `cancelled`。

在项目根目录的 PowerShell 运行。脚本使用现有的 `JUMUSIC_DB_URL` 或 `JUMUSIC_DB_*` 连接配置。

```powershell
python .\scripts\year_report\import_concert_events.py --dry-run
python .\scripts\year_report\import_concert_events.py
python .\scripts\year_report\year_report_contract_builder.py --year 2026 --output .\tools\year-report-app\public\report-contract.json
```

首次导入需要建表权限，也可由管理员执行 `sql/ods_jumusic_concert.sql`。导入账号需要对演出表有读取、插入和更新权限，年报账号需要读取权限。

## 歌曲元数据补录

年报优先使用播放记录中的有效标签。缺失时，按同一 `track_id` 查曲库、已核实的本地补录，再查同一首歌的其他播放记录；同一来源存在冲突时不猜测。未标注专辑的播放不会参加专辑排名。

需要补录时，在被 Git 忽略的 `tmp/year-report/metadata-corrections.json` 中写入对象数组，例如：

```json
[{"track_id":"example.mp3","track_title":"示例歌曲","artist_display":"示例歌手","album_display":"示例专辑"}]
```

仅填写已核实的字段。`track_id` 使用现有播放记录里的文件名或来源条目 ID，不填歌名。生成报告时加 `--metadata-corrections .\tmp\year-report\metadata-corrections.json`；不会改数据库或音频文件。

### 持久化到播放 ODS

要让之后从数据库生成的年报不依赖本地补录文件，在导入曲库及播放记录后，先预览再应用：

```powershell
python .\scripts\year_report\backfill_playback_metadata.py --year 2026 --metadata-corrections .\tmp\year-report\metadata-corrections.json
python .\scripts\year_report\backfill_playback_metadata.py --year 2026 --metadata-corrections .\tmp\year-report\metadata-corrections.json --apply
python .\scripts\year_report\year_report_contract_builder.py --year 2026 --output .\tools\year-report-app\public\report-contract.json
```

没有本地补录文件时省略 `--metadata-corrections`。回填默认只预览；`--apply` 会先在被 Git 忽略的 `tmp/year-report/ods-playback-backup-*.json` 留存拟更新行的新旧值，然后在一个事务内回填目标年度 `dbo.ods_jumusic_play_history.song_title/song_artist/song_album` 中缺失且能核实的字段。原始播放快照、已有有效字段、曲库表和音频文件不变。不会按歌名猜测；曲库文件名重复或候选值跨来源冲突时不写入。上次已写入的字段无需再次补录；新导入的播放可以再次运行回填。账号需要读取曲库和播放表，以及更新播放表相应字段的权限。
