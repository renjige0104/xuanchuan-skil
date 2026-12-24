"""Compile a model-authored local treatment into prompts without a place database."""
import json, re,hashlib
from pathlib import Path
from arc import FX,need,readplan
GROUPS={'01':[1],'02':[2],**{f'g{i:02}':list(range(4*i-1,4*i+3)) for i in range(1,9)},'35':[35],'36':[36]}
SINGLE={f'{i:02}':[i] for i in range(1,37)}
def write(p,s):p.write_text(s,encoding='utf8')
def init(p,name,en,scope):
    need(name and re.fullmatch(r'[\u3400-\u9fffA-Za-z0-9· -]{1,14}',name) and name.strip(),'请提供目标地名简称')
    need(en and re.fullmatch(r"[A-Za-z0-9 .’'\-]{1,45}",en) and en.strip(),'需要英文或拼音')
    need(not p.exists() or not any(p.iterdir()),'新片请用空目录。续作请使用 next。')
    p.mkdir(parents=True,exist_ok=True)
    write(p/'target.json',json.dumps(dict(place=name.strip(),english=en.strip().upper(),scope=scope),ensure_ascii=False))
    write(p/'story.txt','')
    (p/'incoming').mkdir(exist_ok=True)
    print('已建空项目',p,'当前目标',name,scope,'。现在由助手撰写 story.txt 的36行分镜，再调用 plan。')
def compile_plan(p):
    c=json.loads((p/'target.json').read_text(encoding='utf-8-sig'))
    lines=(p/'story.txt').read_text(encoding='utf-8-sig').splitlines()
    lines=[line.strip() for line in lines if line.strip() and not line.lstrip().startswith('#')]
    need(len(lines)==36,f'当前 {len(lines)} 行，应写 36 行')
    c.update(shots=[],regions=[],story_id=hashlib.sha256((p/'story.txt').read_bytes()).hexdigest(),target_id=hashlib.sha256((p/'target.json').read_bytes()).hexdigest())
    for i,line in enumerate(lines,1):
        v=[k.strip() for k in line.split('|')]
        need(len(v)==5,f'第{i}行应为 地区|中文|英文|动效|描述')
        reg,cn,en,fx,desc=v
        need(reg and cn and (en or i==35) and len(desc)>=14 and fx in FX,f'第{i}行需完整地名、中英字幕、合法动效和不少于14字的具体画面')
        need(cn[0] not in '=+-@' and ',' not in cn and len(cn)<=14,f'第{i}行请用简短中文')
        if i==35:need(cn=='这里是' and not en,'第35镜的中英文应为 这里是|')
        if i==36:need([cn,en.upper()]==[c['place'],c['english']],'第36镜须与 target.json 中英文名相符')
        c['shots'].append([cn,en.upper(),desc,fx]);c['regions'].append(reg)
    need(len(set(r[0] for r in c['shots']))==36,'请替换重复镜头标题')
    need(len(set(r[2] for r in c['shots']))==36,'请替换重复画面描述')
    if c['scope']=='province':
        places=c['regions'][:34]
        need(len(set(places))>=4 and max(places.count(v) for v in places)<=17,'省级片请分配至至少四个地域，并避免单一城市占据过半。可按实际地理分区。')
    write(p/'plan.json',json.dumps(c,ensure_ascii=False,indent=2))
    readplan(p)
    d=p/'prompts'
    d.mkdir(exist_ok=True)
    for key,ids in {**GROUPS,**SINGLE}.items():
        write(d/(key+'.txt'),prompt(c,ids))
    print('计划通过。先调用 next 获取生图任务，按返回的编号生成并用 add 加入。')
def prompt(c,ids):
    grid=len(ids)==4
    s='创作一张横向 16:9 超清电影摄影作品，用于中国'+c['place']+'文旅短片。自然用光，细节真实，色彩通透，细微胶片质感。全画面无文字、无水印、无标志、无图形叠加。'
    if grid:s+='构图严格为2行2列四幅独立等大的横向16:9照片，分界在宽高各50%处，无边线、间距或留白。每格都是独立完整摄影，不要跨格连接。'
    else:s+='一张全幅横版照片，禁止拼图和分格。'
    if ids[0]<=34:
        s+='每幅照片内，主体的真实上轮廓形成巨大的浅拱 ∩，不是凹谷。最高点在本幅画面横向50%、纵向43%，圆弧左右两端在画面约80%高度延伸出左右边界，主体占满底部。近距离对称取景，上方三分之一干净平静，正中留空。绝不添加人造弧线。'
    else:
        s+='恢弘开阔的单幅全景，主体和天际线在下方，上方40%干净天空，中央留空。'
    for j,i in enumerate(ids):
        label=c['shots'][i-1][0]
        desc=c['shots'][i-1][2]
        if i<35 and label not in desc and label not in c['regions'][i-1]:
            desc='以'+label+'为主体，'+desc
        s+='\n'+('左上 右上 左下 右下'.split()[j] if grid else '主体')+'，'+c['regions'][i-1]+'，'+desc+'。'
    return s


