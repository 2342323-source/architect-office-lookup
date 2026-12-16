import csv, io, json, re, time, unicodedata, os, random, sys
from collections import defaultdict
from datetime import datetime
from zoneinfo import ZoneInfo
from pathlib import Path
from urllib.parse import urljoin, urlsplit, unquote
from urllib.robotparser import RobotFileParser
import requests
from bs4 import BeautifulSoup
from sources import GOV, GOV_FALLBACK, CITIES, SOURCES
ROOT=Path(__file__).resolve().parents[1]; DATA=ROOT/'data'
UA='ArchitectOfficeLookup/1.0 (public office directory; weekly update)'
SESSION=requests.Session(); SESSION.headers['User-Agent']=UA
ROBOTS={}; LAST={}

def nf(s): return unicodedata.normalize('NFKC',str(s or '')).replace('臺','台').strip()
def norm(s): return ''.join(c for c in nf(s).lower() if c.isalnum())
def name(s): return re.sub(r'(?:聯合)?建築師事務所(?:所)?$|建築事務所$','',norm(s))
def city(s):
    return next((c for c in CITIES if nf(c) in nf(s)), '')
def addr(s):
    t=norm(s); t=re.sub(r'^\d{3,6}(?=\D)','',t)
    # remove duplicated county prefix from directory listings
    for c in CITIES:
        k=norm(c); t=re.sub('^'+k+k,k,t)
    return t
PHONE=re.compile(r'(?<!\d)(?:\+886[ -]?\(?[2-9]\)?|\(?0[2-9]\d{0,2}\)?)[ -]?\d{2,4}[ -]?\d{3,4}(?!\d)')
AREAS=[('02',8),('03',7),('04',8),('05',7),('06',7),('07',7),('08',7),('037',6),('049',7),('082',6),('0836',5),('089',6),('090',7),('091',7),('092',7),('093',7),('094',7),('095',7),('096',7),('097',7),('098',7),('099',7)]
def phone(s):
    t=nf(s); m=PHONE.search(t)
    if not m:return ''
    d=re.sub(r'\D','',m.group()); d='0'+d[3:] if d.startswith('886') else d
    for a,n in sorted(AREAS,key=lambda x:-len(x[0])):
        if d.startswith(a) and len(d)==len(a)+n:
            if d.startswith('09'): out=d[:4]+'-'+d[4:]
            else: out=a+'-'+d[len(a):]
            ext=re.match(r'\s*(?:#|分機|ext\.?|轉)\s*(\d+)',t[m.end():],re.I)
            return out+(' 分機'+ext[1] if ext else '')
    return ''

def request(url, check=True):
    host=urlsplit(url).netloc; origin=f'{urlsplit(url).scheme}://{host}'
    if check:
        if origin not in ROBOTS:
            r=SESSION.get(origin+'/robots.txt',timeout=20)
            if r.status_code in (401,403,429) or r.status_code>=500: raise RuntimeError(f'robots.txt HTTP {r.status_code}: {origin}')
            rp=RobotFileParser(); rp.parse(r.text.splitlines() if r.ok else []); ROBOTS[origin]=rp
        if not ROBOTS[origin].can_fetch(UA,url): raise RuntimeError('robots.txt 禁止 '+url)
    for i in range(3):
        delay=max(2.0,float(ROBOTS[origin].crawl_delay(UA) or 0)) if origin in ROBOTS else 2
        time.sleep(max(0,delay-(time.monotonic()-LAST.get(host,0))))
        try:
            LAST[host]=time.monotonic(); r=SESSION.get(url,timeout=(15,60));
            if r.status_code in (401,403,429): raise PermissionError(f'HTTP {r.status_code}: {url}，停止該來源')
            r.raise_for_status(); return r
        except PermissionError: raise
        except requests.RequestException as e:
            print(f'重試 {i+1}/3 {url}: {e}',flush=True)
            if i==2: raise
            time.sleep(2**i*3)

def decode(b):
    for enc in ('utf-8-sig','big5','cp950'):
        try:return b.decode(enc)
        except UnicodeDecodeError: pass
    raise ValueError('CSV 編碼無法辨識')
def soup(r): return BeautifulSoup(r.content,'html.parser')
def main_list():
    candidates=[]
    try:
        r=request(GOV); s=soup(r)
        for a in s.select('a[href]'):
            h=urljoin(r.url,a['href']); label=a.get_text(' ',strip=True)
            if ('CSV' in label.upper() or '/download' in h or '.csv' in h.lower()) and ('moi.gov.tw' in (urlsplit(h).hostname or '') ): candidates.append(h)
        # Nuxt/JSON embedded URLs
        candidates+=re.findall(r'https?://opdadm\.moi\.gov\.tw/[^\s"<>\\]+/download',r.text)
    except Exception as e: print('資料集頁面解析失敗:',repr(e))
    candidates.append(GOV_FALLBACK)
    errors=[]
    for u in dict.fromkeys(candidates):
        try:
            raw=decode(request(u).content); reader=csv.DictReader(io.StringIO(raw)); fields={norm(x):x for x in (reader.fieldnames or [])}; keys=['開業證號','事務所名稱','事務所所在地','建築師姓名']
            if not all(norm(k) in fields for k in keys):raise ValueError('CSV 欄位不符 '+str(reader.fieldnames))
            rows=list(reader); out={}; invalid=0
            for r in rows:
                cert,office,address,architect=[str(r.get(fields[norm(k)]) or '').strip() for k in keys]
                if not cert or not office:invalid+=1;continue
                k=norm(cert); x={'事務所名稱':office,'建築師姓名':architect,'開業證號':cert,'縣市':city(address),'地址':address,'電話':'','傳真':'','電話來源':'','電話來源網址':'','傳真來源':'','傳真來源網址':''}
                if k in out and (name(out[k]['事務所名稱'])!=name(office) or addr(out[k]['地址'])!=addr(address)):
                    raise ValueError('相同證號有衝突的名稱／地址: '+cert)
                if k in out:
                    if architect and architect not in out[k]['建築師姓名'].split('、'):out[k]['建築師姓名']='、'.join(filter(None,[out[k]['建築師姓名'],architect]))
                else:out[k]=x
            print(f'原始筆數={len(rows)}；去重後家數={len(out)}；缺證號或名稱={invalid}',flush=True)
            if invalid: raise ValueError(f'主名單缺證號／名稱 {invalid} 筆，需人工確認')
            if len(out)<3900:raise ValueError('主名單少於3900')
            return out,len(rows),u
        except Exception as e:errors.append(f'{u}: {e!r}'); print(errors[-1],flush=True)
    raise RuntimeError('政府主名單未取得：'+'; '.join(errors))

# Explicit table headers: only labeled contact cells; no arbitrary numbers from page footer.
def col(h,patterns): return next((i for i,x in enumerate(h) if any(p in norm(x) for p in patterns)),None)
def table_rows(rows,url):
    out=[]; ix=None
    for row in rows:
        r=[str(x or '').strip() for x in row]
        o=col(r,['事務所名稱','事務所','服務單位','公司名稱','事務所全銜']); p=col(r,['電話','tel']); a=col(r,['地址','所在地','通訊']); f=col(r,['傳真','fax']); n=col(r,['姓名','聯絡人']);
        if o is not None and p is not None:ix=(o,p,a,f,n);continue
        if not ix:continue
        get=lambda i:r[i] if i is not None and i<len(r) else ''
        o,p,a,f,n=map(get,ix)
        if o and (phone(p) or phone(f)):out.append(dict(office=o,person=n,address=a,phone=phone(p),fax=phone(f),url=url))
    return out

def lines_of(node): return [nf(x) for x in node.stripped_strings if nf(x)]
def labeled(lines,labels):
    for i,l in enumerate(lines):
        for lab in labels:
            m=re.match(r'^'+lab+r'\s*[:：]\s*(.*)$',l,re.I)
            if m:return m[1] or (lines[i+1] if i+1<len(lines) else '')
    return ''
def office_line(l):
    l=re.sub(r'^(?:事務所名稱|公司名稱)\s*[:：]\s*','',nf(l)); return l if re.fullmatch(r'[^:：\n]{1,45}建築師事務所(?:所)?',l) else ''
def card_rows(s,url):
    out=[]
    for node in s.find_all(string=lambda t:t and bool(office_line(t))):
        office=office_line(node); current=node.parent
        for _ in range(8):
            if current is None or current.name in ('body','html'):break
            ls=lines_of(current); names={name(office_line(l)) for l in ls if office_line(l)}
            if len(names)>1 or len(ls)>65:break
            a=labeled(ls,['事務所地址','地址','公司地址','通訊地址'])
            if not a:
                a=next((l for l in ls if city(l) and re.search(r'(?:路|街|巷|段|號)',l) and len(l)<100),'')
            p=phone(labeled(ls,['事務所電話','聯絡電話','連絡電話','聯繫電話','公司電話','電話','TEL']))
            f=phone(labeled(ls,['事務所傳真','傳真','FAX']))
            # unlabeled contact allowed only within same single-office card with a street address
            if not p and a:
                candidates=[phone(l) for l in ls if re.fullmatch(r'[+()\d\s-]+',l) and phone(l)]
                if len(set(candidates))==1:p=candidates[0]
            if p or f:
                out.append(dict(office=office,person=labeled(ls,['姓名','建築師姓名']),address=a,phone=p,fax=f,url=url));break
            current=current.parent
    return out

def vendor_rows(s,url):
    # Site lists office link followed by rating, phone and address; stop before next listing.
    out=[]; lines=lines_of(s)
    for i,l in enumerate(lines):
        office=office_line(l)
        if not office:continue
        block=[]
        for nxt in lines[i+1:i+12]:
            if office_line(nxt) or '點擊數' in nxt:break
            block.append(nxt)
        a=next((x for x in block if city(x) and re.search(r'路|街|號|巷',x)), '')
        p=next((phone(x) for x in block if re.fullmatch(r'[+()\d\s-]+',x) and phone(x)), '')
        if p and a:out.append(dict(office=office,person='',address=a,phone=p,fax='',url=url))
    return out

def file_rows(r):
    b=r.content; u=r.url; out=[]
    if b.startswith(b'%PDF'):
        import pdfplumber
        with pdfplumber.open(io.BytesIO(b)) as doc:
            for pg in doc.pages:
                for t in pg.extract_tables():out+=table_rows(t,u)
    elif b.startswith(b'PK'):
        import openpyxl
        wb=openpyxl.load_workbook(io.BytesIO(b),read_only=True,data_only=True)
        for sheet in wb:out+=table_rows(sheet.values,u)
    else:out+=table_rows(csv.reader(io.StringIO(decode(b))),u)
    return out

def collect(src):
    u=src['url']; mode=src['mode']; out=[]; errors=[]
    if not u: return [],['尚未找到公開官網名錄']
    if mode=='vendor':
        # 30 listings/page. Read actual maximum from page text; no fabricated records.
        first=request(u); s=soup(first); maxp=re.search(r'第\s*1\s*/\s*(\d+)\s*頁',s.get_text(' ',strip=True)); total=int(maxp[1]) if maxp else 1
        for i in range(1,min(total,150)+1):
            page=u.rsplit('/',1)[0]+'/'+str(i)
            try:
                ss=s if i==1 else soup(request(page)); rr=vendor_rows(ss,page)
                if not rr:errors.append('無法解析廠商列 '+page)
                out+=rr
            except Exception as e:errors.append(f'{page}: {e!r}');break
        if not maxp or total>150:errors.append('分頁總數無法確認或超過安全上限')
        return out,errors
    queue=[(u,0)]; seen=set(); root_host=urlsplit(u).netloc.removeprefix('www.')
    while queue and len(seen)<120:
        page,depth=queue.pop(0)
        if page in seen:continue
        seen.add(page)
        try:
            r=request(page); ct=r.headers.get('Content-Type','');
            if r.content.startswith((b'%PDF',b'PK')) or 'csv' in ct:
                rr=file_rows(r);out+=rr
                if not rr:errors.append('附件無可識別表格 '+page)
                continue
            s=soup(r)
            if mode!='discovery' or depth>0:
                for table in s.select('table'):out+=table_rows([[c.get_text(' ',strip=True) for c in tr.find_all(['td','th'],recursive=False)] for tr in table.select('tr')],r.url)
                out+=card_rows(s,r.url)
            for a in s.select('a[href]'):
                h=urljoin(r.url,a['href']).split('#')[0]; lab=a.get_text(' ',strip=True); host=urlsplit(h).netloc.removeprefix('www.')
                if urlsplit(h).scheme not in ('http','https') or h in seen or h==page:continue
                if mode=='attachments' and depth==0 and host=='www-ws.gov.taipei'.removeprefix('www.') and re.search('建築師.*名單|建築師.*名冊',lab):queue.append((h,depth+1));continue
                if host!=root_host or depth>=3:continue
                if re.search(r'會員名錄|會員名冊|建築師名錄|建築師查詢|會員搜尋|會員查詢|會員通訊錄|會員列表',lab) and not re.search(r'申請|登入|公告|調查|會議',lab):queue.append((h,depth+1))
                elif (mode!='discovery' or depth>0) and (re.fullmatch(r'\d+|下一頁|下頁|Next|›|»',lab,re.I) or office_line(lab) or lab in ('詳細資料','簡介')):queue.append((h,depth+1))
        except Exception as e:
            errors.append(f'{page}: {e!r}')
            if isinstance(e,PermissionError):break
    if queue:errors.append('超過來源安全頁數上限，可能未完整')
    if not out:errors.append('未取得可解析公開電話名錄；可能需登入、JS、表單或尚未公開')
    return out,errors

def choose(x,idx,master):
    ids=idx.get(name(x['office']),[]); a=addr(x['address']); person=norm(x['person'])
    if not ids:return None
    if a:
        matches=[k for k in ids if addr(master[k]['地址'])==a or (len(a)>=9 and (a in addr(master[k]['地址']) or addr(master[k]['地址']) in a))]
        if len(matches)==1:return matches[0]
        # Conflicting street addresses must not be ignored, even for unique names.
        return None
    if person:
        m=[k for k in ids if person in [norm(p) for p in master[k]['建築師姓名'].split('、')]]
        if len(m)==1:return m[0]
    # exact normalized office name only when unique; no fuzzy joins
    return ids[0] if len(ids)==1 and not person else None

def load_json(p,default):return json.loads(p.read_text(encoding='utf-8')) if p.exists() else default

def validate(rows):
    total=len(rows); phones=sum(bool(r['電話']) for r in rows)
    lin=[r for r in rows if name(r['事務所名稱'])=='林振榮' and '金山路150號' in nf(r['地址']) and r['電話']=='05-2837968']
    assert total>=3900,f'總家數 {total} < 3900'
    assert phones>=2000,f'有電話 {phones} < 2000'
    assert lin,'林振榮地址及電話未達驗收'
    assert all(not r['電話'] or (r['電話來源'] and r['電話來源網址']) for r in rows),'電話來源缺漏'
    return total,phones

def run():
    master,raw,government_url=main_list(); idx=defaultdict(list)
    for k,r in master.items():idx[name(r['事務所名稱'])].append(k)
    old=load_json(DATA/'architects.json',[]); old_by={norm(r['開業證號']):r for r in old}; stats=[]; failed=set(); candidates=defaultdict(list)
    for src in SOURCES:
        try: found,errors=collect(src)
        except Exception as e: found,errors=[],[repr(e)]
        dedup={(name(x['office']),addr(x['address']),x['phone'],x['fax']):x for x in found}; matched=set()
        for x in dedup.values():
            k=choose(x,idx,master)
            if k:matched.add(k); candidates[k].append((src,x))
        if errors:failed.add(src['name'])
        status='部分／失敗' if errors else '已取得（未保證完整）'
        info=dict(**src,status=status,fetched=len(dedup),matched=len(matched),errors=errors)
        stats.append(info);print(f"{src['name']}：抓到 {len(dedup)} 筆，比對成功 {len(matched)} 筆；{status}",flush=True)
        for e in errors:print('  '+e,flush=True)
    priorities={s['name']:s['priority'] for s in SOURCES}
    for k,r in master.items():
        prev=old_by.get(k,{})
        for fld,sourcefield,urlfield in [('電話','電話來源','電話來源網址'),('傳真','傳真來源','傳真來源網址')]:
            f='phone' if fld=='電話' else 'fax'; opts=[(s['priority'],s['name'],x['url'],x[f]) for s,x in candidates[k] if x[f]]
            # preserve prior contact on partial/failed source only if registered office still matches
            if prev.get(fld) and prev.get(sourcefield) in failed and name(prev.get('事務所名稱'))==name(r['事務所名稱']) and addr(prev.get('地址'))==addr(r['地址']):
                opts.append((priorities.get(prev[sourcefield],99),prev[sourcefield],prev.get(urlfield,''),prev[fld]))
            if opts:
                best=min(t[0] for t in opts); same=[t for t in opts if t[0]==best]
                # prefer no conflicting number over guessing; preserve previously verified number where same evidence exists
                if len({t[3] for t in same})>1:
                    same=[t for t in same if t[3]==prev.get(fld)]
                if same:r[fld],r[sourcefield],r[urlfield]=same[0][3],same[0][1],same[0][2]
    rows=sorted(master.values(),key=lambda r:(r['縣市'],r['事務所名稱'],r['開業證號'])); total=len(rows); phones=sum(bool(r['電話']) for r in rows)
    print(f'最終總家數 {total}，有電話 {phones}，涵蓋率 {phones/total:.2%}',flush=True)
    counts={c:{'總家數':0,'有電話':0} for c in CITIES+['未辨識']}
    for r in rows:
        q=counts[r['縣市'] or '未辨識'];q['總家數']+=1;q['有電話']+=bool(r['電話'])
    for c,q in counts.items():q['涵蓋率']=round(q['有電話']/q['總家數']*100,2) if q['總家數'] else None;print(c,q)
    # report actual candidates before gate; no partial data replaces published files
    Path('run-report.json').write_text(json.dumps(dict(raw=raw,total=total,phones=phones,coverage=round(100*phones/total,2),cities=counts,sources=stats),ensure_ascii=False,indent=2),encoding='utf-8')
    validate(rows)
    rng=random.Random(9517); groups=defaultdict(list)
    for r in rows:
        if r['縣市'] and r['縣市']!='嘉義市':groups[r['縣市']].append(r)
    for c in rng.sample(sorted(groups),5):print('抽查（資料庫內部，非獨立查證）',json.dumps(rng.choice(groups[c]),ensure_ascii=False))
    meta=dict(status='ready',updated=datetime.now(ZoneInfo("Asia/Taipei")).isoformat(),raw=raw,total=total,phones=phones,coverage=round(100*phones/total,2),cities=counts,government_url=government_url,sources=stats)
    if rows==old and load_json(DATA/'meta.json',{}).get('sources')==stats: print('資料無變更，不更新');return
    for p,obj in [(DATA/'architects.json',rows),(DATA/'meta.json',meta)]:
        tmp=p.with_suffix('.tmp');tmp.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');os.replace(tmp,p)
if __name__=='__main__':run()
