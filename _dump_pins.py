import json, sys
p = r'D:\GitHubSrc\STM32_GPS_SHOW\_netlist.json'
d = json.load(open(p, encoding='utf-8-sig'))
comps = d['components']
want = sys.argv[1:] or ['U1','U10','U3','U4','Q1','U5','U6','LCD2','J9','U2','U7','U9','U8','J1','J2','J3','R3','C50','C51']
for cid,c in comps.items():
    pr=c.get('props',{})
    des=pr.get('Designator','')
    if des not in want: continue
    print('\n===', des, pr.get('DeviceName'), pr.get('Value',''), pr.get('FootprintName',''))
    for num,pi in sorted(c.get('pinInfoMap',{}).items(), key=lambda kv: (len(kv[0]), kv[0])):
        print(f"  {num:>3} {pi.get('name',''):12} -> {pi.get('net','') or '(NC)':20} {pi.get('props',{})}")
