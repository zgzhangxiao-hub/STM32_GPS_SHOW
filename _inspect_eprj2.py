import sqlite3, json
p = r'D:\GitHubSrc\STM32_GPS_SHOW\GPS_SHOW_2026-11-27.eprj2'
c = sqlite3.connect(p)
c.row_factory = sqlite3.Row
for t in ['projects','project_structures','history_data','documents','branches']:
    print('\n===', t)
    cols=[r[1] for r in c.execute(f'pragma table_info("{t}")')]
    print(cols)
    rows=c.execute(f'select * from "{t}" limit 3').fetchall()
    for r in rows:
        d={k:(str(r[k])[:300] if r[k] is not None else None) for k in r.keys()}
        print(d)
