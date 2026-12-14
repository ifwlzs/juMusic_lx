# 年报演出记录

复制 `data/concert_events.example.json` 为 `data/concert_events.json` 并填入个人记录。个人清单只保存在本地。`event_key` 是每场演出的固定 ID。更改时间、地点或参加状态时保留它，重新导入即可更新。时间使用演出当地时间，格式 `YYYY-MM-DD HH:mm`。状态为 `attended`、`planned` 或 `cancelled`。

在项目根目录的 PowerShell 运行。脚本使用现有的 `JUMUSIC_DB_URL` 或 `JUMUSIC_DB_*` 连接配置。

```powershell
python .\scripts\year_report\import_concert_events.py --dry-run
python .\scripts\year_report\import_concert_events.py
python .\scripts\year_report\year_report_contract_builder.py --year 2026 --output .\tools\year-report-app\public\report-contract.json
```

首次导入需要建表权限，也可由管理员执行 `sql/ods_jumusic_concert.sql`。导入账号需要对演出表有读取、插入和更新权限，年报账号需要读取权限。
