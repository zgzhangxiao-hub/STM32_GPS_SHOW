import json, re, sys
p = r'D:\GitHubSrc\STM32_GPS_SHOW\_netlist.json'
d = json.load(open(p, encoding='utf-8-sig'))
comps = d['components']
print('keys', d.keys())
print('component count', len(comps))
# summarize components
rows=[]
for cid,c in comps.items():
    pr=c.get('props',{})
    des=pr.get('Designator','')
    name=pr.get('DeviceName') or pr.get('Name','')
    val=pr.get('Value','')
    fp=pr.get('FootprintName','')
    pins=c.get('pinInfoMap',{})
    nets=sorted({pi.get('net','') for pi in pins.values() if pi.get('net')})
    rows.append((des,name,val,fp,len(pins),nets,cid))
rows.sort(key=lambda r:(r[0].lower(), r[0]))
for des,name,val,fp,n,nets,cid in rows:
    print(f'{des:5} | {name:28} | {val:18} | {fp:32} | pins={n:2} | {", ".join(nets)}')
