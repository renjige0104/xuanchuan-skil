import numpy as np, cv2 as cv, math
from math import sin,cos,pi
from PIL import Image, ImageDraw,ImageFont
import functools
from pathlib import Path
import os
cv.setNumThreads(4)
def fontfile(option,paths):
    for fn in [os.getenv(option)]+paths:
        if fn and Path(fn).is_file(): return fn
    raise SystemExit('找不到字体，请设置 '+option+' 指向可用字体')
cnfont=fontfile('ARC_CN_FONT',['C:/Windows/Fonts/NotoSerifSC-VF.ttf','C:/Windows/Fonts/simsun.ttc','C:/Windows/Fonts/msyh.ttc','/System/Library/Fonts/Supplemental/Songti.ttc','/System/Library/Fonts/PingFang.ttc','/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc','/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc','/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc'])
enfont=fontfile('ARC_EN_FONT',['C:/Windows/Fonts/times.ttf','/System/Library/Fonts/Supplemental/Times New Roman.ttf','/usr/share/fonts/truetype/dejavu/DejaVuSerif.ttf',cnfont])
@functools.lru_cache(None)
def caption(cn,en,dark,size):
    ss=3
    mode=size>65
    h=300 if mode else 204
    m=Image.new('L',(1200*ss,h*ss))
    d=ImageDraw.Draw(m)
    def write(txt,path,sz,cy,spacing,weight=None):
        factor=min(1.,1130/max(1,len(txt)*((sz if weight else sz*.8)+spacing)))
        spacing*=factor
        f=ImageFont.truetype(path,int(sz*ss*factor),index=2 if 'CJK-Regular.ttc' in path else 0)
        if weight and 'NotoSerifSC-VF' in path:f.set_variation_by_axes([weight])
        widths=[f.getlength(c) for c in txt]
        x=(1200*ss-sum(widths)-spacing*(len(txt)-1)*ss)*.5
        for c,w in zip(txt,widths):
            d.text((x,cy*ss),c,font=f,fill=255,anchor='lm')
            x+=w+spacing*ss
    write(cn,cnfont,size,h*.5-(21 if en else 0),size*(.44 if mode else .3),720 if mode else 620)
    if en: write(en,enfont,31 if mode else 20,h*.5+(64 if mode else 32),10 if mode else 4)
    a=cv.resize(np.asarray(m),(1200,h),interpolation=cv.INTER_AREA)
    if dark:a=cv.dilate(a,np.ones((2,2),np.uint8))
    s=cv.GaussianBlur(a,(0,0),4.5)
    g=cv.GaussianBlur(a,(0,0),14)
    mask=np.clip(s*.5+g*1.2,0,149)/255.
    alpha=a/255.
    col=np.array([34,23,16]) if dark else np.array([239,248,255])
    add=alpha[:,:,None]*col
    if dark:add+=((1-alpha)*mask*.78)[:,:,None]*255
    return (add.astype(np.float32),((1-alpha)*(1-mask*(.78 if dark else 1)))[:,:,None].astype(np.float32))
def title(frame,cn,en,dark,cy,size,strength=1):
    add,mul=caption(cn,en,dark,size)
    h,w=add.shape[:2]; roi=frame[cy-h//2:cy+h//2,960-w//2:960+w//2]
    roi[:]=np.clip(roi*(1-strength+strength*mul)+strength*add,0,255)
def gulls(f,t,x,y,scale=1):
    for i,(dx,dy,z) in enumerate([(0,0,1),(-67,19,.71),(-105,-8,.57),(60,-29,.94),(-180,-13,.65)]):
        r=z*scale
        cx=x+(t*(102+z*26)+dx)*scale; cy=y+(dy-18*t+sin(t*3+i)*4)*scale
        a=sin(t*(10.1+i*.46)+i*2)
        for side in [-1,1]:
            vertex=[(0,0),(.27,-.24-.21*a),(.56,-.34-.5*a),(1,-.27-.8*a),(.62,-.15-.45*a),(.28,-.06-.23*a),(0,.14)]
            pts=np.array([[cx+side*px*16*r,cy+(py+side*px*.1)*16*r] for px,py in vertex])
            cv.fillPoly(f,[np.round(pts*16).astype(np.int32)],(46,38,35),lineType=cv.LINE_AA,shift=4)
def specular(f,t,box,count,power,seed,water=True):
    x,y,w,h=box
    roi=f[y:y+h,x:x+w]
    rng=np.random.default_rng(seed)
    yy=rng.integers(0,h,count); xx=rng.integers(0,w,count)
    colors=roi[yy,xx].astype('float32')
    lum=colors[:,1]
    fac=np.clip((lum-80)/155,0,1)**1.8
    rad=rng.uniform(1,4.8,count)
    pulse=np.maximum(0,np.cos(t*rng.uniform(6,16,count)+rng.random(count)*6.28))**6
    v=fac*pulse*power
    if water:xx=np.int32(xx+np.sin(yy*.3+t*4)*4)
    fx=np.zeros_like(roi)
    for j in np.where(v>10)[0]:
        val=float(v[j])
        cv.ellipse(fx,(int(xx[j]),int(yy[j])),(int(rad[j]*(2 if water else .8)),max(1,int(rad[j]*.55))),-15 if water else 0,0,360,(val*.72,val*.95,val),-1,cv.LINE_AA)
    glow=cv.resize(cv.GaussianBlur(cv.resize(fx,(w//4,h//4),interpolation=cv.INTER_AREA),(0,0),2),(w,h))
    cv.addWeighted(fx,.85,glow,2.6,0,fx)
    cv.add(roi,fx,dst=roi)
def steam(frame,t,seed):
    rng=np.random.default_rng(seed)
    vapor=np.zeros((275,960),np.float32)
    for k in range(3):
        x0=[168,708,763][k]+rng.uniform(-38,38)
        for j in range(72):
            age=(j/72+t*.75)%1
            y=248-246*age
            x=x0+age*34*sin(age*6.8+t*2+k*2.1)+16*sin(j*.24+t*2.0+k)
            r=8+age*27
            a=sin(pi*age)**1.3
            
            i,l=int(x),int(y)
            vapor[l,i]+=a*(1.9+sin(j*.34))
    g=cv.GaussianBlur(vapor,(0,0),10,18)*1280+cv.GaussianBlur(vapor,(0,0),4,10)*230
    a=np.clip(cv.resize(g,(1920,550))*.0032,0,.24)[:,:,None]
    frame[:550]=frame[:550]*(1-a)+a*np.array([227,240,251],dtype=np.float32)
def petals(f,t,seed,autumn=False):
    rng=np.random.default_rng(seed)
    for j in range(19):
        p=rng.uniform(0,6.28);s=rng.uniform(.5,1.5)
        x=rng.uniform(-100,1950)+60*t+38*sin(p+t*2.9)
        y=rng.uniform(-150,880)+s*190*t+9*sin(p+t*4.1)
        if 650<x<1270 and y<430:continue
        col=(34,161,243) if autumn else (207,224,250)
        cv.ellipse(f,(int(x),int(y)),(round(9*s),int(1+4*s*abs(cos(p+t*4)))),p*60+113*t,0,360,col,-1,cv.LINE_AA)



