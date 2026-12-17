from reader import *
def duration(minutes,i):
    return round(minutes*60*TIMES[i]/100)
def short(s,n):
    if units(s)<=n:return s
    text=''
    for ch in s:
        if units(text+ch)>n-3:break
        text+=ch
    return text.rstrip()+'…'
def timing(slides):
    script=''.join(a['talk'] for a in slides)
    return round((len(re.findall(r'[\u3400-\u9fff]',script))/210+len(re.findall(r'[A-Za-z0-9]+',script))/130)*60)
def notes(i,a,rows,unit,m):
    return f"第 {i+1} 页  {LABELS[i]}   ·   目标 {duration(m,i)} 秒\n{a['title']}\n{a['point']}\n\n{a['talk']}\n\n核对提示   {check(a,rows)}\n"+'\n'.join(ref(rows,j,unit) for j in a['ids'])
def export(path,slides,rows,unit,name,mode,m):
    path=Path(path)
    if path.suffix.lower()!='.pptx':
        text=f'{name}   /   {mode}\n目标 {m} 分钟    估计口播 {timing(slides)} 秒\n\n'+'\n\n'.join(notes(i,a,rows,unit,m) for i,a in enumerate(slides))
        path.write_text(text,encoding='utf-8-sig')
        return
    with zipfile.ZipFile(BASE/'layout.pptx') as src,zipfile.ZipFile(path,'w',8) as dest:
        for f in src.namelist():
            raw=src.read(f)
            hit=re.fullmatch(r'ppt/(?:slides/slide|notesSlides/notesSlide)([1-5]).xml',f)
            if hit:
                i=int(hit[1])-1
                a=slides[i];ids=a['ids']
                label='原文摘录   /   '+'    '.join(f'E{j} · 第{rows[j][0]}{unit}' for j in ids) if ids else '待补证据'
                quote=rows[ids[0]][1] if ids else '目前未关联原文。请在汇报前补充证据。'
                data=dict(MODE=mode,TITLE=short(a['title'],86),POINT=short(a['point'],158),QUOTE=short(quote,164),REF=label,SOURCE=short(name,104),TIME=f'{duration(m,i)} 秒   /   {m} 分钟',NOTES=notes(i,a,rows,unit,m))
                raw=re.sub(r'@@(\w+)@@',lambda x:escape(data[x[1]]).replace('\n','</a:t></a:r><a:br/><a:r><a:t>'),raw.decode()).encode()
            dest.writestr(f,raw)
