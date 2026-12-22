# Builds the logo pages from which the pictures are taken.
import base64,sys,glob,math
def f(w,i='normal'):
    p=glob.glob(f'/tmp/brand/x-fontsource-barlow-condensed*/package/files/barlow-condensed-latin-{w}-{i}.woff2')[0]
    return base64.b64encode(open(p,'rb').read()).decode()
FONT=''.join(f"@font-face{{font-family:B;font-weight:{w};src:url(data:font/woff2;base64,{f(w)})}}" for w in (600,700,800))
# Emblem: a roundabout seen from above, with one road that takes the long way round and leaves as an arrow.
def emblem(x=0,y=0,s=1,bg=True):
    g=f'<g transform="translate({x},{y}) scale({s})">'
    if bg: g+='<circle r="100" fill="#141c28"/><circle r="100" fill="url(#rim)"/><circle r="93" fill="url(#sky)"/>'
    # ring path: enters from the bottom, goes clockwise all the way, leaves to the right
    road='M -22 118 L -22 74 A 58 58 0 1 1 55 18 L 118 18'
    road='M -20 96 C -20 70 -30 62 -42 44 A 60 60 0 1 1 57 -6 '
    g+='<clipPath id="c"><circle r="93"/></clipPath><g clip-path="url(#c)">'
    g+='<circle r="34" fill="#6fae52"/><circle r="34" fill="none" stroke="#8fca6b" stroke-width="3"/>'
    R=57
    a1=math.radians(52)
    p1=(R*math.cos(a1),R*math.sin(a1))
    d=f'M {-R} 100 L {-R} 0 A {R} {R} 0 1 1 {p1[0]:.1f} {p1[1]:.1f}'
    g+=f'<path d="{d}" fill="none" stroke="#0b1018" stroke-width="37" stroke-linecap="butt" opacity=".55"/>'
    g+=f'<path d="{d}" fill="none" stroke="#f6f3ea" stroke-width="33"/><path d="{d}" fill="none" stroke="#39424f" stroke-width="28"/>'
    g+=f'<path d="{d}" fill="none" stroke="#f2b03e" stroke-width="4.6" stroke-dasharray="15 10" stroke-dashoffset="4"/>'
    # arrow head
    ang=math.degrees(a1)+90
    g+=f'<g transform="translate({p1[0]:.1f},{p1[1]:.1f}) rotate({ang:.1f})"><path d="M -4 -27 L 31 0 L -4 27 Z" fill="#f2b03e" stroke="#141c28" stroke-width="4" stroke-linejoin="round"/></g>'
    # tree on the island
    g+='<rect x="-3.2" y="0" width="6.4" height="20" rx="2" fill="#5a4030"/><ellipse cy="-6" rx="21" ry="12" fill="#2f7a3f"/><ellipse cx="-3" cy="-10" rx="15" ry="7" fill="#46994f"/>'
    g+='</g>'
    if bg: g+='<circle r="96.5" fill="none" stroke="#f2b03e" stroke-width="5"/>'
    return g+'</g>'
DEFS='<defs><radialGradient id="sky" cy="35%"><stop offset="0" stop-color="#2f4a66"/><stop offset="1" stop-color="#18222f"/></radialGradient><linearGradient id="rim" x2="0" y2="1"><stop offset="0" stop-color="#2a3a50"/><stop offset="1" stop-color="#0d131c"/></linearGradient><linearGradient id="gold" x2="0" y2="1"><stop offset="0" stop-color="#ffd27a"/><stop offset=".55" stop-color="#f2b03e"/><stop offset="1" stop-color="#d98a1e"/></linearGradient><linearGradient id="ivory" x2="0" y2="1"><stop offset="0" stop-color="#ffffff"/><stop offset="1" stop-color="#dfe3e6"/></linearGradient><filter id="sh" x="-20%" y="-20%" width="140%" height="150%"><feDropShadow dx="0" dy="6" stdDeviation="7" flood-color="#05080d" flood-opacity=".65"/></filter></defs>'
def word():
    # 1200 x 560 : emblem on the left, name in three rising lines
    t='<g filter="url(#sh)">'
    t+=emblem(190,280,1.72)
    t+='<g font-family="B" font-weight="800">'
    t+='<text x="395" y="163" font-size="128" fill="url(#ivory)" font-weight="700" textLength="700">THE LONG</text>'
    t+='<text x="388" y="339" font-size="214" fill="url(#gold)" letter-spacing="1">WAY</text>'
    t+='<text x="395" y="505" font-size="190" fill="url(#ivory)" textLength="700">ROUND</text></g>'
    t+='<path d="M 742 264 H 1010" stroke="#f6f3ea" stroke-width="72"/><path d="M 742 264 H 1010" stroke="#39424f" stroke-width="62"/><path d="M 754 264 H 1000" stroke="#f2b03e" stroke-width="8" stroke-dasharray="34 22"/><path d="M 996 189 L 1097 264 L 996 339 Z" fill="url(#gold)"/>'
    return t+'</g>'
def page(w,h,body,bg='transparent'):
    return f'<!doctype html><style>{FONT}html,body{{margin:0;background:{bg}}}</style><svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">{DEFS}{body}</svg>'
open('/tmp/brand/logo.html','w').write(page(1140,560,word()))
open('/tmp/brand/icon.html','w').write(page(1024,1024,emblem(512,512,5.05)))

def small():
    R=54; a1=math.radians(52); p1=(R*math.cos(a1),R*math.sin(a1)); d=f'M {-R} 110 L {-R} 0 A {R} {R} 0 1 1 {p1[0]:.1f} {p1[1]:.1f}'
    g='<g transform="translate(128,128) scale(1.26)"><rect x="-101" y="-101" width="202" height="202" rx="46" fill="#1d2a3b"/><clipPath id="k"><rect x="-101" y="-101" width="202" height="202" rx="46"/></clipPath><g clip-path="url(#k)"><circle r="26" fill="#7cc25a"/>'
    g+=f'<path d="{d}" fill="none" stroke="#f6f3ea" stroke-width="40"/><path d="{d}" fill="none" stroke="#4a5666" stroke-width="26"/><g transform="translate({p1[0]:.1f},{p1[1]:.1f}) rotate({math.degrees(a1)+90:.1f})"><path d="M -6 -42 L 44 0 L -6 42 Z" fill="#ffb73a"/></g></g></g>'
    return g
open('/tmp/brand/small.html','w').write(page(256,256,small()))
