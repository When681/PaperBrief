from output import *
import tkinter as tk
from tkinter import ttk, messagebox as msg, filedialog as fd
from tkinter.scrolledtext import ScrolledText
import threading,queue,traceback
BG='#F1F4F1';NAV='#133F40';TEAL='#08766A';SOFT='#DAEFE9';INK='#142F32';MUT='#486661';W='#FFFFFF';LINE='#E1EAE6';ORANGE='#975114';FONT='Microsoft YaHei UI'
def frame(p,col=W,**opts):return tk.Frame(p,bg=col,**opts)
def lab(p,s,size=10,col=INK,bold=False,**kw):
    return tk.Label(p,text=s,font=(FONT,size,'bold' if bold else 'normal'),fg=col,bg=p['bg'],anchor='w',**kw)
def btn(p,s,cmd,bg=LINE,fg=NAV):
    return tk.Button(p,text=s,command=cmd,relief='flat',bd=0,bg=bg,fg=fg,activebackground=SOFT,activeforeground=NAV,font=(FONT,10,'bold'),padx=12,pady=7,cursor='hand2',highlightthickness=0)
def entry(p,var):
    return tk.Entry(p,textvariable=var,bg='#F5F8F7',fg=INK,relief='flat',highlightthickness=1,highlightbackground=LINE,highlightcolor=TEAL,font=(FONT,11))
def area(p,h):
    return ScrolledText(p,height=h,width=8,wrap='char',font=(FONT,11),padx=10,pady=7,relief='flat',bg='#F5F8F7',fg=INK,spacing2=4,spacing3=5,undo=True,selectbackground=TEAL)
def put(t,s):
    t.delete('1.0','end');t.insert('1.0',s);t.edit_reset()
def read(t):return clean(t.get('1.0','end-1c'))
def modal(r,title,w,h):
    d=tk.Toplevel(r,bg=W);d.title(title);d.geometry(f'{min(w,r.winfo_screenwidth()-40)}x{min(h,r.winfo_screenheight()-85)}');d.transient(r);d.grab_set()
    return d
class App:
    def __init__(self,r):
        self.r=r;r.title('PaperBrief    /    科研文献阅读与汇报助手');r.configure(bg=BG)
        w=min(1210,r.winfo_screenwidth()-40);h=min(840,r.winfo_screenheight()-86)
        r.geometry(f'{w}x{h}');r.minsize(min(w,980),min(h,610));r.option_add('*Font',(FONT,10))
        self.m=tk.IntVar(value=5);self.focus=tk.StringVar();self.title=tk.StringVar();self.query=tk.StringVar();self.history=[]
        self.key=tk.StringVar(value=os.getenv('OPENAI_API_KEY',''));self.model=tk.StringVar(value='gpt-4.1-mini')
        head=frame(r,NAV);head.pack(fill='x')
        lab(head,'  ◈   PaperBrief',17,W,True).pack(side='left',ipady=11,padx=8)
        lab(head,'科研文献阅读与汇报',11,'#BADED2').pack(side='left')
        for t,cmd in [('使用说明',self.help),('示例',self.example),('粘贴原文',lambda:self.paste(False)),('导入 PDF / TXT',self.load)]:
            btn(head,t,cmd,'#285253',W).pack(side='right',padx=5,pady=9)
        tail=frame(r,BG);tail.pack(side='bottom',fill='x',padx=16,pady=8)
        btn(tail,'导出 PPTX',lambda:self.save('pptx'),TEAL,W).pack(side='right')
        btn(tail,'导出讲稿',lambda:self.save('txt')).pack(side='right',padx=8)
        btn(tail,'运行记录',self.logs).pack(side='left')
        self.status=lab(tail,'',10,MUT);self.status.pack(side='left',padx=9,fill='x',expand=True)
        bar=frame(r);bar.pack(fill='x',padx=16,pady=10)
        lab(bar,'汇报目标',10,MUT,True).pack(side='left',padx=9,pady=12)
        ttk.Combobox(bar,textvariable=self.m,state='readonly',width=3,values=(3,5,8,10)).pack(side='left')
        lab(bar,'分钟   关注点').pack(side='left',padx=6)
        entry(bar,self.focus).pack(side='left',fill='x',expand=True,ipady=5,padx=6)
        for t,cmd,col,fg in [('运行 AI Agent',self.ai,TEAL,W),('导入 AI 稿',lambda:self.paste(True),SOFT,NAV),('复制 AI 任务',self.copy,SOFT,NAV),('本地摘录',self.local,LINE,NAV)]:
            btn(bar,t,cmd,col,fg).pack(side='right',padx=4)
        main=frame(r,BG);main.pack(fill='both',expand=True,padx=16)
        main.columnconfigure(0,weight=43,uniform='p');main.columnconfigure(1,weight=57,uniform='p');main.rowconfigure(0,weight=1)
        l=frame(main);l.grid(row=0,column=0,sticky='nsew',padx=(0,6))
        right=frame(main);right.grid(row=0,column=1,sticky='nsew',padx=(6,0))
        self.doc=lab(l,'',12,NAV,True);self.doc.pack(fill='x',padx=14,pady=(12,4))
        self.count=lab(l,'',9,MUT);self.count.pack(fill='x',padx=14)
        sf=frame(l);sf.pack(fill='x',padx=14,pady=10)
        se=entry(sf,self.query);se.pack(side='left',fill='x',expand=True,ipady=5);se.bind('<Return>',lambda e:self.find())
        btn(sf,'搜索',self.find).pack(side='left',padx=4);btn(sf,'全部',self.all).pack(side='left')
        lab(l,'单击原句加入或移除本页引用，最多选 3 条',9,MUT).pack(fill='x',padx=14,pady=(0,6))
        self.src=area(l,8);self.src.pack(fill='both',expand=True,padx=14,pady=(0,12))
        self.src.configure(cursor='hand2',undo=False)
        self.src.tag_configure('cite',background=SOFT,foreground=NAV)
        self.src.tag_configure('id',foreground=TEAL,font=(FONT,9,'bold'))
        self.src.bind('<ButtonRelease-1>',self.pick)
        self.mode=lab(right,'',11,ORANGE,True);self.mode.pack(fill='x',padx=14,pady=(12,9))
        tabs=frame(right);tabs.pack(fill='x',padx=12)
        self.tabs=[]
        for i,k in enumerate(LABELS):
            b=btn(tabs,k,lambda i=i:self.goto(i));b.configure(padx=3);b.pack(side='left',fill='x',expand=True,padx=2);self.tabs.append(b)
        lab(right,'幻灯片标题',10,MUT,True).pack(fill='x',padx=14,pady=(9,3))
        entry(right,self.title).pack(fill='x',padx=14,ipady=4)
        lab(right,'核心要点',10,MUT,True).pack(fill='x',padx=14,pady=(8,3))
        self.point=area(right,3);self.point.pack(fill='x',padx=14)
        row=frame(right);row.pack(fill='x',padx=14,pady=5)
        btn(row,'定位引用',self.locate,SOFT).pack(side='right')
        self.cites=lab(row,'',9,TEAL,True);self.cites.pack(side='left',fill='x',expand=True)
        self.clock=lab(right,'',10,MUT,True);self.clock.pack(fill='x',padx=14,pady=(0,4))
        self.talk=area(right,5);self.talk.pack(fill='both',expand=True,padx=14,pady=(0,12))
        self.dirty=False
        self.reset(SAMPLE,'虚构教学示例 · 微凝胶与吸水表现','页',True)
        self.title.trace_add('write',lambda *_:self.edit())
        for t in (self.talk,self.point):t.bind('<<Modified>>',self.changed)
        self.m.trace_add('write',lambda *_:self.refresh())
        r.protocol('WM_DELETE_WINDOW',lambda:r.destroy() if self.ok() else None)
    def changed(self,e):
        if e.widget.edit_modified():
            e.widget.edit_modified(False)
            if self.slides[self.i]['talk']!=read(self.talk) or self.slides[self.i]['point']!=read(self.point):self.edit()
    def edit(self):
        if not self.updating:self.dirty=True;self.commit();self.refresh()
    def ok(self):
        return not self.dirty or msg.askyesno('保留修改','当前稿件可能有未导出的修改，仍要离开当前稿件吗？')
    def log(self,s):
        self.history.append(s);self.status.config(text=s[:54])
    def reset(self,pages,name,unit,demo=False):
        rows=index(pages)
        self.rows=rows;self.name=name;self.unit=unit;self.demo=demo;self.history=[]
        self.doc.config(text=short(name,45))
        blanks=sum(not x.strip() for x in pages)
        self.count.config(text=f'原文  /  {len(pages)} {unit}    ·    {len(rows)} 条证据'+(f'    ·    {blanks} 页无文字，需 OCR' if blanks else '    ·    仅解析文字'))
        self.focus.set('');self.query.set('');self.slides=draft(rows,demo);self.modeName='预写演示稿' if demo else '本地摘录草稿'
        self.i=0;self.dirty=False;self.goto(0,False)
        self.log('演示用虚构数据，不可作为研究证据。导入自己的论文开始。' if demo else '已按关键词匹配原文，可能错配。可手动修改或交由 AI 解读。')
    def example(self):
        if self.ok():self.reset(SAMPLE,'虚构教学示例 · 微凝胶与吸水表现','页',True);self.m.set(5)
    def commit(self):
        self.slides[self.i].update(title=clean(self.title.get()),point=read(self.point),talk=read(self.talk))
    def goto(self,i,commit=True):
        if commit:self.commit()
        self.updating=True;self.i=i;a=self.slides[i]
        self.title.set(a['title']);put(self.point,a['point']);put(self.talk,a['talk'])
        self.updating=False
        for j,b in enumerate(self.tabs):b.configure(bg=TEAL if i==j else LINE,fg=W if i==j else NAV)
        self.refresh();self.locate()
    def refresh(self):
        a=self.slides[self.i];m=self.m.get();secs=timing(self.slides)
        self.clock.config(text=f'逐页讲稿    /    本页目标 {duration(m,self.i)} 秒     ·     整篇预计 {secs//60} 分 {secs%60:02d} 秒')
        self.mode.config(text=('虚构示例   /   ' if self.demo else '')+self.modeName+'     ·     '+f'0{self.i+1} / 05     可直接编辑')
        self.cites.config(text=('  '.join('E'+str(j) for j in a['ids'])+'   '+check(a,self.rows)).strip())
    def show(self,ids,target=None):
        t=self.src;t.configure(state='normal');t.delete('1.0','end');self.line={}
        for j in ids:
            p,s,k=self.rows[j];self.line[j]=int(t.index('end-1c').split('.')[0])
            tags=('cite',) if j in self.slides[self.i]['ids'] else ()
            t.insert('end',f'E{j}    /    第 {p} {self.unit}\n',tags+('id',));t.insert('end',s+'\n',tags)
        if not ids:t.insert('end','没有匹配的原句。请换关键词，或点击「全部」。')
        t.configure(state='disabled')
        if target in self.line:t.yview(str(self.line[target])+'.0')
    def pick(self,e):
        if self.src.tag_ranges('sel'):return
        line=int(self.src.index(f'@{e.x},{e.y}').split('.')[0])
        j=next((j for j,k in self.line.items() if line in (k,k+1)),None)
        if not j:return
        ids=self.slides[self.i]['ids']
        if j in ids:ids.remove(j)
        elif len(ids)<3:ids.append(j)
        else:self.log('已选三条，请先单击取消一条引用。');return
        self.dirty=True;pos=self.src.yview()[0];self.show(list(self.line));self.src.yview_moveto(pos);self.refresh()
    def locate(self):
        self.query.set('');ids=self.slides[self.i]['ids'];target=ids[0] if ids else 1
        self.show(list(self.rows) if len(self.rows)<=750 else list(range(max(1,target-60),min(len(self.rows)+1,target+120))),target)
        if len(self.rows)>750:self.log('已定位到原文附近，点击「全部」查看全文。')
    def all(self):
        self.query.set('');self.show(list(self.rows))
    def find(self):
        q=self.query.get().strip()
        if not q:self.all();return
        if re.fullmatch(r'[Ee]\d+',q):hits=[int(q[1:])] if int(q[1:]) in self.rows else []
        else:hits=search(self.rows,q,500)
        self.show(hits);self.log(f'找到 {len(hits)} 条匹配，最多显示 500 条。支持输入 E 编号。')
    def local(self):
        if not self.ok():return
        self.slides=draft(self.rows);self.modeName='本地摘录草稿';self.goto(0,False);self.log('已按原文匹配候选句。调整时长会改变时间预算，正文需手动或 AI 改写。')
    def load(self):
        if not self.ok():return
        f=fd.askopenfilename(filetypes=[('PDF / TXT','*.pdf *.txt *.md')])
        if f:self.worker(lambda log:extract(f),lambda v:self.reset(v[0],Path(f).name,v[1]),'正在读取文字层…')
    def copy(self):
        s=packet(self.rows,self.unit,self.m.get(),clean(self.focus.get()))
        self.r.clipboard_clear();self.r.clipboard_append(s)
        self.log(f'已复制 {len(s)} 字符，含原文。粘贴给 ChatGPT，再将 JSON 复制到「导入 AI 稿」。')
    def paste(self,isAI):
        if not self.ok():return
        d=modal(self.r,'导入 AI 稿' if isAI else '粘贴原文',720,490)
        lab(d,'粘贴 ChatGPT 返回的完整 JSON。编号须来自当前文献。' if isAI else '粘贴论文正文，空行分段。建议保留章节标题。',11,NAV,True).pack(pady=14)
        t=area(d,10);t.pack(fill='both',expand=True,padx=18)
        def accept():
            try:
                s=t.get('1.0','end-1c').strip()
                if isAI:self.accept(parse(s,self.rows),'导入的 AI 稿')
                else:self.reset(s.split('\f'),'粘贴文稿 · '+short(clean(s),26),'段组')
                d.destroy()
            except Exception as e:msg.showerror('导入失败','请检查内容及证据编号。\n'+str(e)[:200],parent=d)
        btn(d,'确认导入',accept,TEAL,W).pack(pady=12);t.focus_set()
    def save(self,ext):
        self.commit()
        path=fd.asksaveasfilename(defaultextension='.'+ext,filetypes=[(ext.upper(),'*.'+ext)],initialfile=('虚构示例' if self.demo else '文献组会')+'.'+ext)
        if not path:return
        if Path(path).resolve()==(BASE/'layout.pptx').resolve():msg.showwarning('请选择其他文件名','这是程序的模板。');return
        try:
            export(path,self.slides,self.rows,self.unit,self.name,('虚构示例 · ' if self.demo else '')+self.modeName,self.m.get());self.dirty=False
            self.log('已保存 '+Path(path).name+'。PPT 长文缩略，完整文字保留在备注。')
        except Exception as e:msg.showerror('无法保存',str(e))
    def worker(self,fn,done,label):
        d=modal(self.r,'PaperBrief',510,170);lbl=lab(d,label,11,NAV,True);lbl.pack(pady=25)
        q=queue.Queue();stop=threading.Event()
        def cancel():stop.set();d.destroy();self.log('任务已取消。已发出的网络请求可能仍会计费。')
        btn(d,'取消',cancel).pack();d.protocol('WM_DELETE_WINDOW',cancel)
        def log(v):
            if stop.is_set():raise ValueError('任务停止')
            q.put(('log',v))
        def process():
            try:q.put(('ok',fn(log)))
            except Exception as e:q.put(('err',str(e)[:220]))
        def poll():
            if stop.is_set():return
            while not q.empty():
                k,v=q.get()
                if k=='log':lbl.config(text=v[:40]);self.log(v);continue
                d.destroy()
                if k=='err':msg.showerror('任务未完成',v or '请检查文件或模型配置。');return
                try:done(v)
                except Exception as e:msg.showerror('无法解析',str(e)[:200])
                return
            self.r.after(100,poll)
        threading.Thread(target=process,daemon=True).start();self.r.after(100,poll)
    def accept(self,data,mode):
        self.slides=data;self.modeName=mode;self.goto(0,False);self.dirty=True
        self.log('已检查引用编号。请逐页核对原意、数字和单位。')
    def ai(self):
        if not self.ok():return
        d=modal(self.r,'运行 AI Agent',580,395)
        lab(d,'使用 OpenAI API 分析当前材料',14,NAV,True).pack(pady=16)
        lab(d,'将发送关注点、文献摘录和检索到的原句，短文可能包含全文。\n最多 7 次模型请求，按 API 用量计费。请确认有权发送。\n密钥仅在本次运行期间保留。无密钥可改用「复制 AI 任务」。',10,MUT,justify='left').pack(pady=4)
        for name,var in [('模型',self.model),('API Key',self.key)]:
            lab(d,name).pack(anchor='w',padx=28,pady=(10,3));e=entry(d,var);e.pack(fill='x',ipady=6,padx=28)
        e.config(show='●')
        def go():
            key=self.key.get().strip();model=self.model.get().strip();m=self.m.get();focus=clean(self.focus.get())
            if not key or not model:msg.showwarning('缺少设置','请填写模型和 API Key。',parent=d);return
            d.destroy()
            self.worker(lambda log:agent(self.rows,self.unit,m,focus,key,model,log),lambda data:self.accept(data,'Agent 解读稿'),'正在查找证据…')
        btn(d,'确认发送并运行',go,TEAL,W).pack(pady=18)
    def logs(self):
        msg.showinfo('本篇运行记录','\n'.join(self.history[-20:]))
    def help(self):
        msg.showinfo('使用说明','① 导入文字型 PDF、TXT 或粘贴中英文原文。扫描件请先做 OCR。\\n\\n② 本地只匹配原句，英文会保留。左侧可搜关键词或 E 编号，单击句子可增删引用。\\n\\n③ 需要中文解读时，选择时长、填写关注点，复制 AI 任务发给 ChatGPT，复制返回的 JSON 并导入。或用自己的 API Key 运行 Agent。\\n\\n④ 检查引用、数据与语义，编辑讲稿，再导出 PPT 和讲稿。语速按每分钟 210 个汉字或 130 个英文词估算。\\n\\n文档不会自动保存。调整目标时长后，请重新生成或手改稿件。'.replace('\\n','\n'))
if __name__=='__main__':
    root=tk.Tk();App(root);root.mainloop()
