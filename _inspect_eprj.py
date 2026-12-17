import sqlite3, sys, os
p = r'D:\GitHubSrc\STM32_GPS_SHOW\GPS_SHOW_2026-11-27.eprj2'
c = sqlite3.connect(p)
print('TABLES')
for row in c.execute("select name, sql from sqlite_master where type='table'"):
    print(row[0], '|', (row[1] or '')[:200].replace('\n',' '))
print('COUNTS')
for row in c.execute("select name from sqlite_master where type='table'"):
    name=row[0]
    try:
        n=c.execute(f'select count(*) from "{name}"').fetchone()[0]
        print(name, n)
    except Exception as e:
        print(name, 'ERR', e)
