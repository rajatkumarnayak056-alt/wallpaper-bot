import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

def _font(size):
    for p in ['/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',
              '/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf',
              '/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf']:
        try: return ImageFont.truetype(p, size)
        except Exception: pass
    return ImageFont.load_default()

def hx(s):
    s = s.lstrip('#'); return tuple(int(s[i:i+2],16) for i in (0,2,4))

def mix(c1,c2,t): return tuple(int(a+(b-a)*t) for a,b in zip(c1,c2))
def darken(c,f=0.72): return tuple(int(x*f) for x in c)

def grad(w,h,stops,angle=90):
    a=math.radians(angle); dx,dy=math.cos(a),math.sin(a)
    xs=np.linspace(0,1,w)[None,:]; ys=np.linspace(0,1,h)[:,None]
    t=xs*dx+ys*dy; t=(t-t.min())/(np.ptp(t)+1e-9)
    pos=np.array([p for p,_ in stops],dtype=float)
    cols=np.array([c for _,c in stops],dtype=float)
    out=np.zeros((h,w,3))
    for ch in range(3): out[:,:,ch]=np.interp(t,pos,cols[:,ch])
    return Image.fromarray(out.astype('uint8'))

def mesh(w,h,colors,seed=0,blur=None):
    rng=random.Random(seed)
    arr=np.zeros((h,w,3)); arr[:]=np.array(colors[0],dtype=float)
    yy,xx=np.mgrid[0:h,0:w]
    for c in colors[1:]:
        cx,cy=rng.random(),rng.random()
        d2=((xx/w)-cx)**2+(((yy/h)-cy)*(h/w))**2
        m=np.clip(1-np.sqrt(d2)/0.62,0,1)**1.5
        arr=arr*(1-m[...,None])+np.array(c,dtype=float)*m[...,None]
    img=Image.fromarray(arr.astype('uint8'))
    return img.filter(ImageFilter.GaussianBlur(blur or w//14))

def dots(img,color=(255,255,255),alpha=30,seed=0):
    w,h=img.size; step=max(18,w//45); rr=max(1.2,step*0.075)
    d=ImageDraw.Draw(img,'RGBA'); rng=random.Random(seed)
    for y in range(step//2,h,step):
        for x in range(step//2,w,step):
            if rng.random()<0.12: continue
            a=alpha*(0.35+0.65*abs(math.sin((x*0.9+y*1.3)/(step*9))))
            d.ellipse([x-rr,y-rr,x+rr,y+rr],fill=color+(int(a),))

def vignette(img,strength=0.34):
    w,h=img.size
    yy,xx=np.mgrid[0:h,0:w]
    d=np.sqrt(((xx/w-0.5)*2)**2+((yy/h-0.5)*2)**2)
    m=np.clip(1-strength*np.clip(d-0.5,0,None)**1.7,0,1)
    arr=np.asarray(img).astype(float)*m[:,:,None]
    return Image.fromarray(arr.astype('uint8'))

def grain(img,seed=0,amt=6):
    rng=np.random.default_rng(abs(int(seed))%(2**31))
    arr=np.asarray(img).astype(np.int16)
    n=rng.integers(-amt,amt+1,arr.shape[:2])[:,:,None]
    return Image.fromarray(np.clip(arr+n,0,255).astype('uint8'))

def particles(img,seed,color=(255,255,255),n=42,amax=110):
    w,h=img.size; rng=random.Random(seed); d=ImageDraw.Draw(img,'RGBA')
    for _ in range(n):
        x,y=rng.random()*w,rng.random()*h*0.92
        r=rng.uniform(1.2,4.0); a=int(rng.uniform(25,amax))
        d.ellipse([x-r,y-r,x+r,y+r],fill=color+(a,))

def glow(img,center,r,color,alpha=90):
    w,h=img.size
    g=Image.new('RGBA',(w,h),(0,0,0,0)); dg=ImageDraw.Draw(g)
    dg.ellipse([center[0]-r,center[1]-r,center[0]+r,center[1]+r],fill=color+(alpha,))
    g=g.filter(ImageFilter.GaussianBlur(max(8,r*0.55)))
    img.alpha_composite(g)

def ring(img,center,r,color,width=8,alpha=170):
    d=ImageDraw.Draw(img,'RGBA')
    d.ellipse([center[0]-r,center[1]-r,center[0]+r,center[1]+r],outline=color+(alpha,),width=width)

def subject(base, fn, center, scale, fill, sh_alpha=110, tint=(8,10,16)):
    w,h=base.size
    sh_dy=int(scale*0.05); sh_blur=max(18,int(scale*0.045))
    layer=Image.new('RGBA',(w,h),(0,0,0,0))
    d=ImageDraw.Draw(layer)
    def T(p): return (center[0]+(p[0]-0.5)*scale, center[1]+(p[1]-0.55)*scale)
    fn(d,T,fill,darken(fill,0.7),scale)
    a=layer.split()[3]
    sh=Image.new('RGBA',(w,h),(0,0,0,0))
    blk=Image.new('RGBA',(w,h),tint+(sh_alpha,))
    sh.paste(blk,(0,sh_dy),mask=a)
    sh=sh.filter(ImageFilter.GaussianBlur(sh_blur))
    base.alpha_composite(sh); base.alpha_composite(layer)

def fox(d,T,fill,dark,s):
    P=lambda pts:[T(p) for p in pts]
    d.polygon(P([(0.20,0.06),(0.34,0.34),(0.10,0.32)]),fill=fill)
    d.polygon(P([(0.80,0.06),(0.66,0.34),(0.90,0.32)]),fill=fill)
    d.polygon(P([(0.24,0.12),(0.30,0.30),(0.16,0.28)]),fill=dark)
    d.polygon(P([(0.76,0.12),(0.70,0.30),(0.84,0.28)]),fill=dark)
    d.polygon(P([(0.11,0.31),(0.89,0.31),(0.50,0.96)]),fill=fill)
    d.polygon(P([(0.40,0.62),(0.60,0.62),(0.50,0.90)]),fill=dark)

def kitty(d,T,fill,dark,s):
    P=lambda pts:[T(p) for p in pts]
    d.polygon(P([(0.30,0.10),(0.40,0.20),(0.60,0.20),(0.68,0.10),(0.66,0.36),(0.50,0.44),(0.34,0.36)]),fill=fill)
    d.polygon(P([(0.38,0.36),(0.62,0.36),(0.72,0.72),(0.70,0.96),(0.30,0.96),(0.28,0.72)]),fill=fill)
    d.line([T((0.70,0.90)),T((0.86,0.82)),T((0.88,0.66))],fill=fill,width=max(3,int(s*0.045)),joint='curve')
    for ex in (0.44,0.56):
        e=T((ex,0.26)); r=s*0.018
        d.ellipse([e[0]-r,e[1]-r,e[0]+r,e[1]+r],fill=dark)

def whale(d,T,fill,dark,s):
    P=lambda pts:[T(p) for p in pts]
    light=mix(fill,(255,255,255),0.35)
    d.polygon(P([(0.06,0.52),(0.42,0.30),(0.68,0.36),(0.74,0.52),(0.60,0.66),(0.24,0.66)]),fill=fill)
    d.polygon(P([(0.70,0.48),(0.92,0.30),(0.86,0.50),(0.94,0.64),(0.72,0.58)]),fill=dark)
    d.polygon(P([(0.10,0.58),(0.62,0.58),(0.56,0.66),(0.24,0.66)]),fill=light)
    e=T((0.30,0.42)); r=s*0.012
    d.ellipse([e[0]-r,e[1]-r,e[0]+r,e[1]+r],fill=dark)

def bird(d,T,fill,dark,s):
    P=lambda pts:[T(p) for p in pts]
    d.polygon(P([(0.52,0.02),(0.74,0.40),(0.50,0.46)]),fill=fill)
    d.polygon(P([(0.22,0.50),(0.76,0.44),(0.66,0.72),(0.34,0.72)]),fill=fill)
    d.polygon(P([(0.76,0.44),(0.94,0.48),(0.76,0.54)]),fill=dark)
    d.polygon(P([(0.24,0.52),(0.06,0.62),(0.22,0.66)]),fill=dark)
    e=T((0.62,0.50)); r=s*0.012
    d.ellipse([e[0]-r,e[1]-r,e[0]+r,e[1]+r],fill=dark)

def coupe(d,T,fill,dark,s):
    P=lambda pts:[T(p) for p in pts]
    light=mix(fill,(255,255,255),0.28)
    d.polygon(P([(0.04,0.86),(0.04,0.70),(0.10,0.66),(0.24,0.52),(0.40,0.44),(0.60,0.42),(0.70,0.47),(0.84,0.53),(0.94,0.62),(0.96,0.72),(0.96,0.86)]),fill=fill)
    d.polygon(P([(0.30,0.52),(0.42,0.46),(0.60,0.44),(0.68,0.49),(0.62,0.55)]),fill=light)
    for wx in (0.26,0.76):
        c=T((wx,0.86)); r=s*0.085
        d.ellipse([c[0]-r,c[1]-r,c[0]+r,c[1]+r],fill=(20,22,28,255))
        r2=r*0.45
        d.ellipse([c[0]-r2,c[1]-r2,c[0]+r2,c[1]+r2],fill=light)

def suv(d,T,fill,dark,s):
    P=lambda pts:[T(p) for p in pts]
    light=mix(fill,(255,255,255),0.28)
    d.polygon(P([(0.04,0.86),(0.04,0.68),(0.10,0.66),(0.16,0.50),(0.24,0.44),(0.66,0.42),(0.78,0.50),(0.90,0.58),(0.96,0.68),(0.96,0.86)]),fill=fill)
    d.polygon(P([(0.20,0.52),(0.26,0.46),(0.62,0.44),(0.74,0.52),(0.66,0.58),(0.26,0.58)]),fill=light)
    for wx in (0.24,0.76):
        c=T((wx,0.86)); r=s*0.085
        d.ellipse([c[0]-r,c[1]-r,c[0]+r,c[1]+r],fill=(20,22,28,255))
        r2=r*0.45
        d.ellipse([c[0]-r2,c[1]-r2,c[0]+r2,c[1]+r2],fill=light)

def text3d(img, word, center, fill, w, alpha=255):
    d=ImageDraw.Draw(img,'RGBA')
    size=int(w*0.17 if len(word)<=5 else w*0.135)
    f=_font(size)
    depth=max(3,int(w*0.010))
    for i in range(depth,0,-1):
        d.text((center[0]+i*1.4, center[1]+i*1.4), word, font=f, fill=(10,12,18,255), anchor='mm')
    d.text(center, word, font=f, fill=fill+(alpha,), anchor='mm')

def island(img,rng,w,h,fill,accent):
    cx=w*rng.uniform(0.4,0.6); cy=h*rng.uniform(0.38,0.46)
    glow(img,(cx,cy),w*0.42,accent,alpha=60)
    sh=Image.new('RGBA',(w,h),(0,0,0,0)); ds=ImageDraw.Draw(sh)
    ds.ellipse([cx-w*0.28,cy+h*0.10,cx+w*0.28,cy+h*0.16],fill=(0,0,0,130))
    sh=sh.filter(ImageFilter.GaussianBlur(int(w*0.05)))
    img.alpha_composite(sh)
    lay=Image.new('RGBA',(w,h),(0,0,0,0)); dl=ImageDraw.Draw(lay)
    top=fill; mid=darken(fill,0.8); bot=darken(fill,0.55)
    dl.ellipse([cx-w*0.30,cy-h*0.035,cx+w*0.30,cy+h*0.035],fill=top+(255,))
    dl.polygon([(cx-w*0.30,cy),(cx+w*0.30,cy),(cx+w*0.16,cy+h*0.075),(cx-w*0.10,cy+h*0.075)],fill=mid+(255,))
    dl.polygon([(cx-w*0.10,cy+h*0.055),(cx+w*0.16,cy+h*0.055),(cx+w*0.05,cy+h*0.11),(cx-w*0.045,cy+h*0.11)],fill=bot+(255,))
    rx=cx+w*0.34; ry=cy-h*0.02
    dl.polygon([(rx-w*0.05,ry),(rx+w*0.03,ry-w*0.012),(rx+w*0.055,ry+w*0.014),(rx-w*0.02,ry+w*0.03)],fill=top+(255,))
    img.alpha_composite(lay)

STYLES={
 'nothing':dict(name='Nothing dot matrix',bg=[(0,hx('#0a0a0a')),(1,hx('#181818'))],fill='#e8e8e8',accent='#e8e8e8',accents=['#e8e8e8','#9aa0a6']),
 'iphone':dict(name='iPhone vibrant mesh',mesh=['#5b7cfa','#a78bfa','#f472b6','#fde68a','#4adede'],fill='#ffffff',accent='#f472b6',accents=['#f472b6','#4adede']),
 'pixel':dict(name='Pixel bold blocks',bg=[(0,hx('#14171c')),(1,hx('#1e232b'))],fill='#eceff4',accent='#8ab4f8',accents=['#8ab4f8','#fdd663','#81c995']),
 'samsung':dict(name='Samsung pastel soft',mesh=['#c7d2fe','#fbcfe8','#ddd6fe','#bfdbfe'],fill='#ffffff',accent='#a5b4fc',accents=['#a5b4fc','#f9a8d4']),
 'oneplus':dict(name='OnePlus dark red',bg=[(0,hx('#0c0c0e')),(1,hx('#1a1a1e'))],fill='#f5f5f5',accent='#eb0028',accents=['#eb0028']),
 'xiaomi':dict(name='Xiaomi dark orange',bg=[(0,hx('#111114')),(1,hx('#1c1c20'))],fill='#ffffff',accent='#ff6900',accents=['#ff6900']),
 'glass':dict(name='Glass dark cyan',bg=[(0,hx('#05070d')),(1,hx('#0d1526'))],fill='#e8fbff',accent='#22d3ee',accents=['#22d3ee']),
}
WORDS=['FOCUS','DREAM','GRIND','CALM','RISE','FLOW','2027','BEAST','23:59','ZEN']

def build_bg(style_key,rng,w,h):
    st=STYLES[style_key]
    if 'mesh' in st:
        cols=[hx(c) for c in st['mesh']]
        return mesh(w,h,cols,seed=rng.randrange(10**6))
    return grad(w,h,st['bg'],angle=90)

def blocks(img,rng,w,h,style_key):
    d=ImageDraw.Draw(img,'RGBA')
    accs=[hx(c) for c in STYLES[style_key]['accents']]
    d.ellipse([-w*0.10,h*rng.uniform(0.10,0.16),w*0.55,h*rng.uniform(0.32,0.40)],fill=accs[0]+(235,))
    d.ellipse([w*rng.uniform(0.45,0.60),h*rng.uniform(0.28,0.36),w*1.12,h*rng.uniform(0.54,0.62)],fill=accs[1%len(accs)]+(235,))

def generate(style_key,cat,seed,w=1080,h=2340):
    rng=random.Random(f"{style_key}|{cat}|{seed}")
    st=STYLES[style_key]
    img=build_bg(style_key,rng,w,h).convert('RGBA')
    if style_key in ('oneplus','xiaomi','glass'):
        glow(img,(w*rng.uniform(0.35,0.65),h*0.42),w*0.50,hx(st['accent']),alpha=85)
    if style_key=='oneplus':
        ring(img,(w*0.5,h*0.44),w*0.34,hx(st['accent']),width=max(4,int(w*0.010)))
    if style_key=='pixel':
        blocks(img,rng,w,h,style_key)
    if cat=='animals':
        fn=rng.choice([fox,kitty,whale,bird])
        cx=w*rng.uniform(0.34,0.66); cy=h*rng.uniform(0.40,0.50); s=w*rng.uniform(0.52,0.66)
        subject(img,fn,(cx,cy),s,hx(st['fill']))
    elif cat=='cars':
        fn=rng.choice([coupe,suv])
        cx=w*0.5; cy=h*rng.uniform(0.36,0.44); s=w*rng.uniform(0.78,0.88)
        subject(img,fn,(cx,cy),s,hx(st['fill']))
    elif cat=='text':
        word=rng.choice(WORDS)
        text3d(img,word,(w*0.5,h*0.44),hx(st['fill']),w)
    elif cat=='abstract':
        island(img,rng,w,h,hx(st['fill']),hx(st['accent']))
    if style_key=='nothing':
        dots(img,seed=seed)
    particles(img,seed+1,color=hx(st['fill']) if style_key in ('nothing','glass') else (255,255,255))
    img=vignette(img,0.30 if style_key!='nothing' else 0.42)
    img=grain(img,seed+2,6 if style_key!='nothing' else 4)
    return img.convert('RGB')
