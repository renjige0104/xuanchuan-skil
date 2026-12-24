"""Tool bridge. The host model selects local subjects, writes the treatment and calls
its own image tool. This module only handles files and deterministic production."""
import sys,json,argparse,hashlib,os,re,shutil
from pathlib import Path
from arc import need,readplan,loadtools,produce,ROOT
from story import init,compile_plan,SINGLE,GROUPS,prompt,write
ALL={**GROUPS,**SINGLE}
def dump(o):print(json.dumps(o,ensure_ascii=False,indent=2))
def digest(b):return hashlib.sha256(b).hexdigest()
def fileid(f):return digest(f.read_bytes())
def state(p):
    f=p/'index.json'
    return json.loads(f.read_text(encoding='utf-8-sig')) if f.exists() else {}
def save(p,rec):
    q=p/'index.tmp'
    write(q,json.dumps(rec,ensure_ascii=False,indent=2))
    q.replace(p/'index.json')
def compiled(p):
    need((p/'plan.json').is_file(),'先完成 story.txt 并执行 plan')
    c=readplan(p)
    need(c.get('story_id')==fileid(p/'story.txt') and c.get('target_id')==fileid(p/'target.json'),'分镜已修改，请重新执行 plan。未受影响的图片可继续使用。')
    return c
def fingerprint(c,key):
    return digest(prompt(c,ALL[key]).encode())
def active(p,c):
    rec=state(p);ok={};invalid=[]
    for k,r in rec.items():
        if k not in ALL:continue
        f=p/'frames'/(k+'.png')
        if f.is_file() and r['prompt']==fingerprint(c,k) and r['image']==fileid(f):ok[k]=r
        else:invalid.append(k)
    return ok,invalid
def todo(p,c,single=False):
    ok,bad=active(p,c)
    missing=[]
    for key,ids in GROUPS.items():
        if key in ok:continue
        opens=[f'{i:02}' for i in ids if f'{i:02}' not in ok]
        if not opens:continue
        if single or len(opens)<len(ids):missing+=opens
        else:missing.append(key)
    return missing,bad,ok
def add(p,c,k,src,replace):
    import cv2 as cv,numpy as np
    need(k in ALL,'编号不正确，用 next 查看')
    need(src and src.is_file(),'--file 应是刚由生图工具输出的本地图片路径')
    rec=state(p)
    dest=p/'frames'/(k+'.png')
    im=cv.imdecode(np.fromfile(str(src),dtype=np.uint8),cv.IMREAD_COLOR)
    need(im is not None,'图片解码失败，重新保存生图结果')
    h,w=im.shape[:2]
    need(1.38<=w/h<=2.05 and min(w,h)>=(600 if k.startswith('g') else 432),'需要横版图，四宫格建议 2K。若工具无法生成合格四格，用 next --single 逐镜补。')
    need(float(im.std())>3,'画面接近纯色，请重画')
    data=cv.imencode('.png',im,[cv.IMWRITE_PNG_COMPRESSION,2])[1].tobytes()
    sig=digest(data)
    pid=fingerprint(c,k)
    for key,r in rec.items():
        if sig==r['image']:
            need(k==key and pid==r['prompt'],'重复图片或旧分镜图片，请提供当前编号的新图')
            if dest.exists() and fileid(dest)==sig:print('已登记',k);return
    if dest.exists():
        need(replace or k not in active(p,c)[0],'已存在合格文件。确需重画添加 --replace')
        hist=p/'history';hist.mkdir(exist_ok=True)
        shutil.copyfile(dest,hist/(k+'-'+fileid(dest)[:12]+'.png'))
    dest.parent.mkdir(exist_ok=True)
    tmp=dest.with_suffix('.part');tmp.write_bytes(data);tmp.replace(dest)
    rec[k]=dict(prompt=pid,image=sig,size=[w,h])
    save(p,rec)
    print('已登记',k,w,h,'下一步执行 next')
def cli():
    a=argparse.ArgumentParser()
    a.add_argument('cmd',choices=['check','init','plan','next','add','preview','render'])
    a.add_argument('project',nargs='?',type=Path)
    a.add_argument('--place');a.add_argument('--en')
    a.add_argument('--scope',choices=['province','city','county'],default='city')
    a.add_argument('--id');a.add_argument('--file',type=Path)
    for flag in ['replace','silent','single']:a.add_argument('--'+flag,action='store_true')
    b=a.parse_args()
    if b.cmd=='check':loadtools(b.silent);return
    need(b.project,'缺少项目目录')
    p=b.project.resolve()
    need(p!=ROOT and ROOT not in p.parents,'把成片项目放在技能安装目录之外')
    if b.cmd=='init':init(p,b.place,b.en,b.scope);return
    need((p/'target.json').exists(),'先用 init 新建空项目')
    if b.cmd=='plan':compile_plan(p);return
    c=compiled(p)
    if b.cmd=='add':add(p,c,b.id,b.file,b.replace);return
    missing,bad,ok=todo(p,c,b.single)
    if b.cmd=='next':
        k=b.id or (missing[0] if missing else None)
        need(not k or k in ALL,'错误的镜头编号')
        msg=dict(target=c['place'],remaining=missing,invalid=bad,action='generate_image' if k else 'preview')
        if k:msg.update(id=k,shots=ALL[k],prompt=prompt(c,ALL[k]),instructions='调用当前助手的生图工具。原图保存到项目的 incoming 或工具默认目录后执行 add，勿把提示词当成成片。')
        dump(msg);return
    need(not missing,'还有生图任务，请执行 next 检查 '+str(missing))
    c['available']=list(ok)
    adj=p/'adjust.json'
    c['adjust']=json.loads(adj.read_text(encoding='utf-8-sig')) if adj.exists() else {}
    identity=digest(json.dumps([c,ok],sort_keys=True,ensure_ascii=False).encode())
    dest=p/'output'
    ticket=p/'review.id'
    if b.cmd=='render':
        need(ticket.is_file() and ticket.read_text()==identity,'请先运行 preview 并检查本次预览。')
    produce(p/'frames',c,dest,b.cmd,b.silent)
    if b.cmd=='preview':write(ticket,identity)
if __name__=='__main__':cli()
