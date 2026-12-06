import sqlite3, random, hashlib, datetime as dt, json
import numpy as np
random.seed(12); np.random.seed(12)
db='/home/claude/sr12/feedback_dw.db'
import os
if os.path.exists(db): os.remove(db)
con=sqlite3.connect(db); con.executescript(open('/home/claude/sr12/schema.sql').read())
c=con.cursor()
# dim_date
months=['січень','лютий','березень','квітень','травень','червень','липень','серпень','вересень','жовтень','листопад','грудень']
d=dt.date(2026,1,1)
while d<=dt.date(2026,12,31):
    c.execute("insert into dim_date values(?,?,?,?,?,?,?,?,?,?)",(int(d.strftime('%Y%m%d')),d.isoformat(),d.day,d.isocalendar()[1],d.month,months[d.month-1],d.strftime('%Y-%m'),(d.month-1)//3+1,d.year,int(d.weekday()>=5)))
    d+=dt.timedelta(1)
# departments
deps=[('CARD','Кардіологія','Головний корпус'),('NEUR','Неврологія','Головний корпус'),('SURG','Хірургія','Головний корпус'),
('THER','Терапія','Поліклініка'),('PEDI','Педіатрія','Поліклініка'),('LAB','Лабораторія','Поліклініка'),
('REHB','Реабілітація','Реабілітаційний центр'),('RECP','Приймальне відділення','Реабілітаційний центр')]
for i,x in enumerate(deps,1): c.execute("insert into dim_department values(?,?,?,?)",(i,*x))
chs=[('Паперова анкета',0),('Мобільний застосунок',1),('Кол-центр',0),('Кіоск у відділенні',1),('E-mail',1)]
for i,x in enumerate(chs,1): c.execute("insert into dim_channel values(?,?,?)",(i,*x))
# concepts: (name,parent,category,domain,base_sentiment)
con_def=[
('Комунікація з лікарем',None,'Комунікація','Клінічний',0.35),
('Пояснення діагнозу','Комунікація з лікарем','Комунікація','Клінічний',0.2),
('Ввічливість персоналу','Комунікація з лікарем','Комунікація','Сервісний',0.4),
('Ефективність лікування',None,'Лікування','Клінічний',0.3),
('Полегшення симптомів','Ефективність лікування','Лікування','Клінічний',0.25),
('Побічні ефекти','Ефективність лікування','Лікування','Клінічний',-0.45),
('Біль під час процедур','Ефективність лікування','Лікування','Клінічний',-0.4),
('Організація прийому',None,'Організація','Організаційний',0.0),
('Час очікування','Організація прийому','Організація','Організаційний',-0.5),
('Запис на прийом','Організація прийому','Організація','Організаційний',-0.1),
('Передача інформації між відділеннями','Організація прийому','Організація','Організаційний',-0.3),
('Інфраструктура',None,'Інфраструктура','Сервісний',0.0),
('Чистота палат','Інфраструктура','Інфраструктура','Сервісний',0.25),
('Харчування','Інфраструктура','Інфраструктура','Сервісний',-0.25),
('Навігація в корпусі','Інфраструктура','Інфраструктура','Сервісний',-0.2),
('Безпека пацієнта',None,'Безпека','Клінічний',0.1),
('Дотримання гігієни','Безпека пацієнта','Безпека','Клінічний',0.3),
('Помилки в призначеннях','Безпека пацієнта','Безпека','Клінічний',-0.7),
('Вартість і оплата',None,'Фінанси','Організаційний',-0.2),
('Прозорість цін','Вартість і оплата','Фінанси','Організаційний',-0.3),
]
name2k={}
for i,(n,p,cat,dom,b) in enumerate(con_def,1): name2k[n]=i
for i,(n,p,cat,dom,b) in enumerate(con_def,1):
    c.execute("insert into dim_concept values(?,?,?,?,?)",(i,n,name2k.get(p),cat,dom))
rel=[]
for n,p,*_ in con_def:
    if p: rel.append((name2k[n],'is_a',name2k[p],1.0))
for a,b_,w in [('Час очікування','Запис на прийом',.8),('Побічні ефекти','Ефективність лікування',.6),('Помилки в призначеннях','Передача інформації між відділеннями',.9),
 ('Пояснення діагнозу','Полегшення симптомів',.5),('Прозорість цін','Запис на прийом',.4)]:
    rel.append((name2k[a],'causes' if a in('Помилки в призначеннях','Час очікування') else 'related_to',name2k[b_],w))
rel.append((name2k['Дотримання гігієни'],'part_of',name2k['Безпека пацієнта'],1.0))
c.executemany("insert or ignore into concept_relation values(?,?,?,?)",rel)
# patients SCD2
age=['<18','18-34','35-49','50-64','65+']; diag=['Серцево-судинні','Неврологічні','Хірургічні','Загальні','Педіатричні']
risks=['низький','середній','високий']
pat_versions={}  # pseudo -> list of (key, from, to, risk)
pk=1
for p in range(1,361):
    pseudo=hashlib.sha1(f'patient{p}'.encode()).hexdigest()[:12]
    a=random.choice(age); g=random.choice(['Ж','Ч']); dg=random.choice(diag); r=random.choices(risks,[.5,.33,.17])[0]
    if random.random()<.25 and r!='високий':
        sw=dt.date(2026,random.randint(4,9),random.randint(1,28)); r2=risks[risks.index(r)+1]
        vs=[(pk,dt.date(2026,1,1),sw-dt.timedelta(1),r,0),(pk+1,sw,dt.date(9999,12,31),r2,1)]
    else: vs=[(pk,dt.date(2026,1,1),dt.date(9999,12,31),r,1)]
    for k,f,t,rr,cur in vs:
        c.execute("insert into dim_patient values(?,?,?,?,?,?,?,?,?)",(k,pseudo,a,g,dg,rr,f.isoformat(),t.isoformat(),cur))
    pk+=len(vs); pat_versions[pseudo]=vs
pseudos=list(pat_versions)
dep_bias={1:-.05,2:0,3:-.05,4:.05,5:.15,6:.05,7:.1,8:-.25}
dep_rt={1:30,2:28,3:40,4:20,5:18,6:15,7:25,8:55}
ch_bias={1:.05,2:-.05,3:-.1,4:0,5:-.05}
ch_w=[.15,.35,.15,.25,.10]
ncon=len(con_def); ids=list(range(1,ncon+1))
leafw=[1 if con_def[i][1] else .4 for i in range(ncon)]
rows=[]; fid=0
for _ in range(4000):
    fid+=1
    day=dt.date(2026,1,1)+dt.timedelta(random.randint(0,333))
    ps=random.choice(pseudos)
    vs=[v for v in pat_versions[ps] if v[1]<=day<=v[2]][0]
    dep=random.choices(range(1,9),[1,1,1,1.4,1.2,.8,.9,1.2])[0]; ch=random.choices(range(1,6),ch_w)[0]
    k=random.choices([1,2,3],[.5,.35,.15])[0]
    cs=set(np.random.choice(ids,size=k,replace=False,p=np.array(leafw)/sum(leafw)))
    risk_pen={'низький':.05,'середній':0,'високий':-.1}[vs[3]]
    trend=0.0004*(day-dt.date(2026,1,1)).days   # поступове покращення
    rh=None if random.random()<.12 else max(1,np.random.gamma(2,dep_rt[dep]/2))
    for ck in cs:
        s=con_def[ck-1][4]+dep_bias[dep]+ch_bias[ch]+risk_pen+trend+np.random.normal(0,.35)
        s=float(np.clip(s,-1,1)); neg=int(s<-0.2)
        r=None if rh is None else round(float(rh*(0.7 if neg else 1.1)),1)
        rows.append((int(day.strftime('%Y%m%d')),vs[0],dep,ch,int(ck),f'F{fid:05d}',1,neg,round(s,3),r))
c.executemany("insert into fact_feedback_mention values(?,?,?,?,?,?,?,?,?,?)",rows)
con.commit()
print('fact rows',len(rows),'patients',pk-1)
