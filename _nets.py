import json, collections
p = r'D:\GitHubSrc\STM32_GPS_SHOW\_netlist.json'
d = json.load(open(p, encoding='utf-8-sig'))
comps = d['components']
netpins=collections.defaultdict(list)
for cid,c in comps.items():
    pr=c.get('props',{})
    des=pr.get('Designator','')
    for num,pi in c.get('pinInfoMap',{}).items():
        net=pi.get('net','')
        if not net: continue
        netpins[net].append(f"{des}.{num}({pi.get('name','')})")
print('=== SINGLE-PIN NETS')
for net,pins in sorted(netpins.items()):
    if len(pins)==1:
        print(f'{net:20} {pins[0]}')
print('\n=== NET COUNTS')
for net,pins in sorted(netpins.items(), key=lambda kv:(-len(kv[1]),kv[0])):
    print(f'{net:24} {len(pins):2}  {", ".join(pins)}')
