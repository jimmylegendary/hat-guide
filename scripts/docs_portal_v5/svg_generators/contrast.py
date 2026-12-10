# WCAG 2.x contrast for the design tokens used by the SVG diagrams, widgets and viewer.
def lin(c):
    c/=255
    return c/12.92 if c<=0.03928 else ((c+0.055)/1.055)**2.4
def lum(h):
    h=h.lstrip('#'); r,g,b=[int(h[i:i+2],16) for i in (0,2,4)]
    return 0.2126*lin(r)+0.7152*lin(g)+0.0722*lin(b)
def cr(a,b):
    la,lb=lum(a),lum(b); hi,lo=max(la,lb),min(la,lb); return (hi+0.05)/(lo+0.05)
LIGHT=dict(bg='#f6f7fb',surface='#ffffff',surface2='#eceff6',ink='#1b2133',muted='#465068',soft='#566078',
           rule_strong='#7a849a',accent='#b83c0a',accent_tint='#fdece2',link='#1d4ed8',link_tint='#e8efff',
           danger='#b42323',danger_tint='#fde8e8',ok='#1f7a45',ok_tint='#e3f4ea')
DARK=dict(bg='#12151f',surface='#1b2030',surface2='#262c40',ink='#eef1f8',muted='#bac2d6',soft='#9ea8bf',
          rule_strong='#6b7691',accent='#ff9d66',accent_tint='#3a2a21',link='#8fb3ff',link_tint='#1c2846',
          danger='#ff9494',danger_tint='#3d1d1d',ok='#6fd29a',ok_tint='#15321f')
TEXT_PAIRS=[('ink','bg'),('ink','surface'),('ink','surface2'),('muted','bg'),('muted','surface'),('muted','surface2'),
            ('soft','bg'),('soft','surface'),('soft','surface2'),
            ('accent','bg'),('accent','accent_tint'),('accent','surface'),
            ('link','bg'),('link','link_tint'),('link','surface'),
            ('danger','bg'),('danger','danger_tint'),('danger','surface'),
            ('ok','bg'),('ok','ok_tint'),('ok','surface'),
            ('ink','accent_tint'),('ink','link_tint'),('ink','danger_tint'),('ink','ok_tint')]
UI_PAIRS=[('rule_strong','bg'),('rule_strong','surface'),('accent','bg'),('link','bg'),('danger','bg'),('ok','bg'),('muted','bg')]
if __name__=='__main__':
    for name,T in (('LIGHT',LIGHT),('DARK',DARK)):
        print(f"== {name}  text pairs (need >= 4.5)")
        bad=[]
        for a,b in TEXT_PAIRS:
            r=cr(T[a],T[b]); flag='' if r>=4.5 else '  <-- FAIL'
            if flag: bad.append((a,b,round(r,2)))
            print(f"  {a:12s} on {b:12s} {r:5.2f}{flag}")
        print(f"== {name}  non-text pairs (need >= 3.0)")
        for a,b in UI_PAIRS:
            r=cr(T[a],T[b]); print(f"  {a:12s} vs {b:12s} {r:5.2f}{'' if r>=3 else '  <-- FAIL'}")
        print("FAILS:",bad)
