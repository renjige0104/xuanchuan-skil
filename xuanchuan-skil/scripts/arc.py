"""Local-only timeline, prompt builder and MP4 exporter for the city-arc-film Skill."""
import sys,os,json,shutil,subprocess as sp,argparse,re,functools
from pathlib import Path
if hasattr(sys.stdout,'reconfigure'): sys.stdout.reconfigure(encoding='utf-8')
ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'assets'
SOUND=ASSETS/'original.m4a'
HASH='6dd7ac69732df91c1bed7df768b720d31522f20cd1ca31f170766a1b5fabf38a'
CUT=[0,39,71,102,118,133,148,164,180,196,213,229,246,262,272,285,295,309,322,343,356,366,376,385,392,401,410,419,429,436,444,453,461,469,481,521,604]
FX='none birds water glint petals steam leaves'.split()
def need(ok,msg):
    if not ok: raise SystemExit(msg)
def exe(name):
    p=shutil.which(name)
    if not p:
        p=shutil.which(name,path=str(Path.home()/'ffmpeg'/'bin'))
    need(p,'缺少 '+name)
    return p
def run(*args):
    return sp.check_output(list(map(str,args))).decode('utf-8').strip()
def audio_hash(path):
    return run(exe('ffmpeg'),'-v','error','-i',path,'-map','0:a:0','-c','copy','-f','hash','-').split('=')[-1]
def readplan(base):
    f=base/'plan.json'
    need(f.is_file(),'缺少 '+str(f))
    cfg=json.loads(f.read_text(encoding='utf-8-sig'))
    need(cfg['scope'] in ('city','province','county'),'scope 应为 city、county 或 province')
    need(re.fullmatch(r'[\u3400-\u9fffA-Za-z0-9· -]{1,14}',cfg['place']),'地名格式错误')
    shots=cfg['shots']
    need(len(shots)==36,'需要 36 个镜头')
    for i,r in enumerate(shots,1):
        need(isinstance(r,list) and len(r)==4 and all(isinstance(s,str) for s in r) and r[0].strip() and r[2].strip() and r[3] in FX,'检查第 %d 镜，格式为 [中文,英文,视觉描述,动效]'%i)
    need(shots[-1][:2]==[cfg['place'],cfg['english']] and shots[-2][0]=='这里是','最后两镜应为这里是、目标地名，中英文一致')
    need(len(set(x[0] for x in shots))==36,'检查重复的镜头名')
    return cfg
def loadtools(silent):
    global cv,np,m
    try:
        import cv2 as cv,numpy as np,motion as m
    except ImportError as e:raise SystemExit('当前 Python 缺依赖 '+str(e)+'，见 references/production.md')
    need('libx264' in run(exe('ffmpeg'),'-hide_banner','-encoders'),'需要带 libx264 的 FFmpeg')
    exe('ffprobe')
    if not silent:
        need(SOUND.is_file(),'缺少原声 assets/original.m4a，不能换歌。')
        need(audio_hash(SOUND)==HASH,'音轨与参考原声不一致，检查安装包。')
    print('环境通过',m.cnfont,'无声' if silent else '东莞原声校验一致')
def asset(base,stem):
    if stem not in allowed:return None
    return next((p for ext in ['.png','.jpg','.jpeg','.webp'] if (p:=base/(stem+ext)).is_file()),None)
@functools.lru_cache(maxsize=3)
def photo(f):
    im=cv.imdecode(np.fromfile(str(f),dtype=np.uint8),cv.IMREAD_COLOR)
    need(im is not None,'无法解码 '+str(f))
    return im
def locate(base,i):
    single=asset(base,'%02d'%i)
    if single:return single,None
    if 3<=i<=34:
        k=(i-3)//4+1
        return asset(base,'g%02d'%k),(i-3)%4
    return None,None
def original(base,i):
    path,q=locate(base,i)
    im=photo(path)
    if q is not None:
        h,w=im.shape[0]//2,im.shape[1]//2
        y,x=q//2*h,q%2*w
        p=max(4,round(.012*h))
        im=im[y+p:y+h-p,x+p:x+w-p]
    h,w=im.shape[:2]
    need(w>=460 and h>=250 and 1.35<w/h<2.12,'第 %d 镜尺寸异常，请生成横版 16:9'%i)
    return im
def crest(im):
    # Vote for a smooth arched top silhouette with similarly directed edges across the image.
    img=cv.resize(im,(288,162),interpolation=cv.INTER_AREA)
    img=cv.GaussianBlur(img,(5,5),1.2)
    gx=cv.Sobel(img,cv.CV_32F,1,0)
    gy=cv.Sobel(img,cv.CV_32F,0,1)
    chan=np.argmax(np.abs(gy),axis=2)[:,:,None]
    gx=np.take_along_axis(gx,chan,axis=2)[:,:,0]
    gy=np.take_along_axis(gy,chan,axis=2)[:,:,0]
    x=np.arange(24,265,2)
    norm=(x-144)/144.
    offsets=np.arange(38,90,1)
    signals=[]
    for depth in range(34,109,4):
        y=np.rint(offsets[:,None]+depth*(.84*norm**2+.16*norm**4)).astype(int)
        y=np.minimum(y,160)
        a,b=gx[y,x],gy[y,x]
        slope=depth/144*(1.68*norm+.64*norm**3)
        score=np.clip(abs(b)/120,0,1)*np.exp(-1.6*abs(a+slope*b)/(abs(b)+28))
        votes=np.maximum((score*(b>0)).mean(1),(score*(b<0)).mean(1))
        signals.append(votes)
    a=np.max(signals,axis=0)
    weight=a*(1-.0036*abs(offsets-65))
    best=np.argmax(weight)
    guess=float(offsets[best]/162)
    conf=float(a[best])
    return round(guess if conf>.173 else .42,3),round(conf,3)
def savejpg(p,im):
    cv.imencode('.jpg',im,[cv.IMWRITE_JPEG_QUALITY,94])[1].tofile(str(p))
def frame(im,idx,shot,opt,j):
    i=idx+1
    t=j/30
    length=CUT[i]-CUT[idx]
    u=j/length
    cn,en,_,fx=shot
    h,w=im.shape[:2]
    full=i>=35
    zoom=opt.get('zoom',1)
    need(1<=zoom<=1.5 and 0.15<=opt.get('apex',.43)<=.7,'检查第 %d 镜的 zoom 或 apex'%i)
    z=(1.018+.058*u if full else 1.06+(u-.5)*min(.085,length/440)*(1 if i%3 else -1))*zoom
    s=max(1920/w,1080/h)*z
    left=np.clip(960-w*s*opt.get('cx',.5),1920-w*s,0)
    top=(1080-h*s)*.44 if full else 464-h*s*opt.get('apex',.423)
    top=max(1080-h*s,min(220,top))
    f=cv.warpAffine(im,np.float32([[s,0,left],[0,s,top]]),(1920,1080),flags=cv.INTER_CUBIC,borderMode=cv.BORDER_REPLICATE)
    if top>5:
        n=int(top)+32
        g=np.minimum(1,np.arange(n)[::-1]/48).astype(np.float32)[:,None,None]
        band=cv.resize(f[:n],(160,30),interpolation=cv.INTER_AREA)
        blur=cv.resize(cv.GaussianBlur(band,(0,0),3.6),(1920,n),interpolation=cv.INTER_LINEAR)
        f[:n]=f[:n]*(1-g)+blur*g
    if fx=='birds':m.gulls(f,t,1390,189,.96)
    if fx=='steam':m.steam(f,t,i)
    if fx in ('petals','leaves'):m.petals(f,t,i,fx=='leaves')
    if fx=='water':m.specular(f,t,(0,897,1920,183),6800,140,i)
    if fx=='glint':m.specular(f,t,(0,470,1920,610),2400,118,i,False)
    cy=int(1080*opt.get('cy',.225 if full else .247))
    need(160<=cy<=530,'字幕纵向位置不合适')
    lum=cv.cvtColor(f[cy-65:cy+65,760:1160],cv.COLOR_BGR2GRAY)
    dark=opt.setdefault('dark',bool(lum.mean()>146))
    yy,xx=np.ogrid[-150:150,-450:450]
    a=np.exp(-(yy/105.)**2-(xx/232.)**2).astype(np.float32)[:,:,None]*min(.54,.07+lum.std()/140)
    r=f[cy-150:cy+150,510:1410]
    r[:]=r*(1-a)+(248 if dark else 7)*a
    m.title(f,cn,en,dark,cy,118 if i==36 else 86 if i==35 else 57)
    if i==36 and j>=length-13:f=cv.convertScaleAbs(f,alpha=(length-j-1)/12)
    return f
def produce(base,cfg,out,command,silent):
    global allowed
    allowed=cfg['available']
    loadtools(silent)
    missing=[i for i in range(1,37) if not locate(base,i)[0]]
    need(not missing,'缺少镜头 '+str(missing))
    out.mkdir(parents=True,exist_ok=True)
    place=cfg['place']
    name=place+'·圆弧'+('无声版' if silent else '原声版')
    final=out/(name+'.mp4')
    num=1
    while final.exists():
        num+=1
        final=out/(name+'-'+str(num)+'.mp4')
    proof=[]; report={}
    rows=['镜号,起始帧,起始秒,结束秒,画面']
    for n,shot in enumerate(cfg['shots']):
        im=original(base,n+1)
        opt=cfg.get('adjust',{}).get(str(n+1),{})
        cfg.setdefault('adjust',{})[str(n+1)]=opt
        if n<34:
            apex,conf=crest(im)
            opt.setdefault('apex',apex)
            report[n+1]=dict(title=shot[0],apex=opt['apex'],confidence=conf,inspect=conf<.19)
        f=frame(im,n,shot,opt,(CUT[n+1]-CUT[n])//2)
        proof.append(cv.resize(f,(384,216),interpolation=cv.INTER_AREA))
        if n==35:savejpg(out/(place+'·封面.jpg'),f)
        rows.append('%02d,%d,%.3f,%.3f,%s'%(n+1,CUT[n],CUT[n]/30,CUT[n+1]/30,shot[0]))
    (out/'alignment.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print('请重点检查弧线较难识别的镜头', [k for k,v in report.items() if v['inspect']])
    savejpg(out/(place+'·分镜.jpg'),np.vstack([np.hstack(proof[x:x+4]) for x in range(0,36,4)]))
    (out/(place+'·时间表.csv')).write_text('\n'.join(rows),encoding='utf-8-sig')
    if command=='preview':print(out);return
    need(not final.exists(),'已有成片，请使用新的输出目录')
    import tempfile
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        target=Path(tmp)/'render.mp4'
        cmd=[exe('ffmpeg'),'-v','error','-nostdin','-f','rawvideo','-pix_fmt','bgr24','-s','1920x1080','-framerate','30','-i','pipe:0']
        if not silent:cmd+=['-i',str(SOUND),'-map','0:v:0','-map','1:a:0','-c:a','copy']
        cmd+=['-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,unsharp=5:5:0.3:3:3:0','-c:v','libx264','-preset','fast','-crf','16','-threads','8','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',str(target)]
        with sp.Popen(cmd,stdin=sp.PIPE) as proc:
            for n,shot in enumerate(cfg['shots']):
                im=original(base,n+1)
                opt=cfg.get('adjust',{}).get(str(n+1),{})
                for j in range(CUT[n+1]-CUT[n]):
                    proc.stdin.write(frame(im,n,shot,opt,j).tobytes())
                print(n+1,shot[0],flush=True)
            proc.stdin.close()
            need(proc.wait()==0,'编码失败')
        data=json.loads(run(exe('ffprobe'),'-v','error','-show_streams','-of','json',target))['streams']
        v=data[0]
        need((v['width'],v['height'],v['nb_frames'],v['avg_frame_rate'])==(1920,1080,'604','30/1'),'视频参数校验失败')
        if not silent:need(audio_hash(target)==HASH,'原声校验失败')
        run(exe('ffmpeg'),'-v','error','-xerror','-i',target,'-f','null','-')
        target.rename(final)
    print('已通过解码与参数校验',final)
