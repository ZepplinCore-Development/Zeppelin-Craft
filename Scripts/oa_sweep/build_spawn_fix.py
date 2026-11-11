import csv,sys,json
rows=list(csv.DictReader(open('sw_class.tsv'),delimiter='\t'))
INVIS_GO_ENTRY={188215,181431}         # Collision PC Size, Fury Trap (display 7735 / 1287)
SIGN={26309:0.117,26312:0.117,26297:0.117,26551:0.153,26552:0.153}
fix=[];hold=[]
for r in rows:
    b=float(r['bury']); z=float(r['z']); oa=float(r['oa']); st=float(r['stock']); g=int(r['guid']); e=int(r['entry'])
    name=r['name']
    if r['kind']=='go' and g in SIGN: fix.append((r,round(z+SIGN[g],4),'signpost pointer, lifted with its post doodad')); continue
    if b<=0.05: continue
    if (r['kind']=='go' and e in INVIS_GO_ENTRY) or name.startswith('[DND]') or 'Trigger' in name or 'Event Generator' in name: continue
    if r['kind']=='go' and e in (2110,2112,2123,2124,10082,10083,28035,28037,28042,28043,179725,179726,179727,179728,179732,179733,179734,179743,179744): continue
    if r['cls']=='outdoor':
        if b>1.5: hold.append((r,'outdoor floor >1.5 under OA (sewer/canal)')); continue
        fl=float(r['wmo_floor']); fix.append((r,round(z+(oa-fl),4),f'WMO floor {fl:.3f} -> OA ground {oa:.3f}'))
    elif r['cls']=='nowmo' and abs(z-st)<0.3 and b>=0.1 and b<=1.5:
        fix.append((r,round(z+(oa-st),4),f'stock ground {st:.2f} -> OA ground {oa:.3f}'))
    elif r['cls'] in('nowmo','outdoor_hole','nowmo_hole') and b<=1.5:
        hold.append((r,'no WMO floor and not on stock ground'))
json.dump([(r['kind'],int(r['guid']),int(r['entry']),r['name'],float(r['x']),float(r['y']),float(r['z']),nz,why) for r,nz,why in fix],open('fix.json','w'))
print(len(fix),'fix',len(hold),'hold')
for r,why in hold: print('HOLD',r['kind'],r['guid'],r['name'],r['bury'],r['cls'],why)
