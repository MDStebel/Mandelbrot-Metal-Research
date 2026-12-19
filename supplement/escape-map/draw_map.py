"""Draw the recorded Mac preview comparison as a vector SVG. Requires summary.txt inputs."""
from pathlib import Path
from collections import Counter
from html import escape
from summarize import load,W,H,readmask,pack,N
out=Path(__file__).resolve().parent
actual=load('preview')
reference=load('decimal160')
assert load('decimal80')==reference
assert actual==load('fast')
assert readmask('preview')==readmask('fast')
assert pack(actual,48)==pack(reference,48)
def classify(a,r):
    if a==r==0:return 2
    if not a or not r:raise ValueError('Budget classification differs')
    d=a-r
    if d==-1: return 0
    if d==0: return 1
    if d==19: return 3
    if 20<=d<=22: return 4
    if 23<=d<=29: return 5
    raise ValueError(d)
groups=[classify(a,r) for a,r in zip(actual,reference)]
palette=['#6940E0','#D5EDE9','#17334C','#FDE3AE','#E59041','#9C3B0E']
labels=['1 early','Same update','No escape by 48','19 late','20–22 late','23–29 late']
hist=Counter(groups)
assert hist=={0:2,1:65534,2:257,3:49087,4:16448,5:513}
assert [(i%W-W//2,i//W-H//2) for i,g in enumerate(groups) if g==0]==[(19,-1),(19,1)]

# 300 dpi, with 2 × 2 output pixels per source cell and 24 × 24 in detail.
width=489.6; height=218.88; tick='#50697C'; ink='#153147'; muted='#354D60'; black='#111719'
parts=[f'<svg xmlns="http://www.w3.org/2000/svg" width="2040" height="912" viewBox="0 0 {width} {height}"><rect width="{width}" height="{height}" fill="white"/>']
def rect(x,y,w,h,fill,stroke='none',th=.6):
    parts.append(f'<rect x="{x:.3f}" y="{y:.3f}" width="{w:.3f}" height="{h:.3f}" fill="{fill}" stroke="{stroke}" stroke-width="{th}" />')
def line(x,y,u,v,col=tick,th=.55):
    parts.append(f'<line x1="{x}" y1="{y}" x2="{u}" y2="{v}" stroke="{col}" stroke-width="{th}"/>')
def text(x,y,s,sz=9.45,col=ink,b=False,a='start'):
    parts.append(f'<text x="{x}" y="{y}" font-family="Arial, sans-serif" font-size="{sz}" font-weight="{700 if b else 400}" text-anchor="{a}" fill="{col}">{escape(s)}</text>')
def number(i):
    return str(i).replace('-','−')
def plot(x0,y0,L,R,T,B,scale,xticks,yticks):
    w=(R-L+1)*scale; h=(B-T+1)*scale
    ix=lambda x: x0+(x-L+.5)*scale
    iy=lambda y: y0+(y-T+.5)*scale
    parts.append('<g shape-rendering="crispEdges">')
    for y in range(T,B+1):
        x=L
        while x<=R:
            index=(y+H//2)*W+x+W//2
            g=groups[index]
            end=x+1
            while end<=R and groups[index+end-x]==g:end+=1
            rect(x0+(x-L)*scale,y0+(y-T)*scale,(end-x)*scale,scale,palette[g])
            x=end
    parts.append('</g>')
    rect(x0,y0,w,h,'none','#7893A6',.6)
    for x in xticks:
        line(ix(x),y0+h,ix(x),y0+h+2.75)
        text(ix(x),184,number(x),9.25,muted,False,'middle')
    for y in yticks:
        line(x0-2.75,iy(y),x0,iy(y))
        text(x0-5,iy(y)+3,number(y),9.25,muted,False,'end')
    return ix,iy

text(10,14.8,'First detected escape differs for 66,050 of 131,841 pixels near −2',12.8,black,True)
text(10,28.6,'Mac preview versus 160-digit calculation. Both axes show offsets from (−2, 0) in steps of 10⁻²⁰.',9.5,muted)
text(30.24,42.6,'Full crop, 513 × 257 pixels',9.8,ink,True)
text(309.60,42.6,'Detail, 29 × 21 pixels',9.8,ink,True)
X,Y=plot(30.24,48,-256,256,-128,128,.48,(-256,-128,0,128,256),(-128,-64,0,64,128))
x,y=plot(309.60,49.20,-4,24,-10,10,5.76,(-4,0,8,19,24),(-10,-5,0,5,10))
rect(X(-4)-.24,Y(-10)-.24,29*.48,21*.48,'none','#FFFFFF',2.1)
rect(X(-4)-.24,Y(-10)-.24,29*.48,21*.48,'none',ink,.8)
line(X(24)+.24,Y(-10)-.24,183,84,ink,.65)
text(186,84,'Detail',9.4,ink,True)
text(351,72,'Offset (19, −1)',9.45,'#412299',True)
line(408,75,x(19),y(-1)-5,'#412299',.75)
text(351,148,'Offset (19, +1)',9.45,'#412299',True)
line(408,139,x(19),y(1)+5,'#412299',.75)
line(10,189,479.6,189,'#ABBECF',.6)
for i in range(6):
    col=[12,163,321][i%3]; row=[201.3,214.2][i//3]
    rect(col,row-7.2,10,7.2,palette[i],tick,.35)
    text(col+15,row,f'{labels[i]} ({hist[i]:,} pixels)',9.35,ink)
(out/'error-map.svg').write_text('\n'.join(parts+['</svg>']))
