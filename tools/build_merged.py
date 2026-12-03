"""把網頁原始碼和資料庫匯出的 JSON 合成一個可以離線打開的 merged.html（唯讀快照）。
用法：python3 tools/build_merged.py container-tracking.html <db 匯出資料夾> merged.html
<db 匯出資料夾> 底下要有 bls/、plans/（可選 ports/），每筆一個 JSON。"""
import json, glob, os, sys, datetime as dt
src, dbdir, out = sys.argv[1:4]
def load(col):
    docs = []
    for f in sorted(glob.glob(os.path.join(dbdir, col, '*.json'))):
        d = json.load(open(f, encoding='utf8')); d = d.get('data', d)
        for k in ('updatedBy', 'createdBy'): d.pop(k, None)
        docs.append({'id': os.path.basename(f)[:-5], 'data': d})
    return docs
data = {c: load(c) for c in ('bls', 'plans', 'ports')}
snap = dt.date.today().strftime('%Y/%m/%d')
stub = """<script>
// 離線快照：用內嵌資料取代 claude.ai 資料庫，唯讀
window.__SNAP=%s;
(function(){
  const D=window.__SNAP;
  const snap=docs=>({docs:docs.map(x=>({id:x.id,data:()=>JSON.parse(JSON.stringify(x.data))}))});
  const q={orderBy(){return q},limit(){return q},get:async()=>({docs:[]})};
  const col=name=>({onSnapshot(f){ setTimeout(()=>f(snap(D[name]||[])),0); return ()=>{}; },
    doc:()=>({update:async()=>{},set:async()=>{},delete:async()=>{}}), add:async()=>{}, ...q});
  window.claude={use:async k=>k==='db'?{collection:col}:k==='user'?{id:async()=>null,can:async()=>false,profiles:async()=>({})}:null};
})();
</script>
""" % json.dumps(data, ensure_ascii=False).replace('</', '<\\/')
banner = ('<div style="background:#FFA62B;color:#132447;font:700 13px/1.5 \'Noto Sans TC\',sans-serif;padding:8px 16px;text-align:center">'
          f'離線快照：資料截至 {snap}（{len(data["bls"])} 張 BL），唯讀，不能修改。要看最新資料請找 Amber。</div>')
h = open(src, encoding='utf8').read()
assert h.count('<div class="wrap">') == 1 and h.count('<script>\nconst CARRIERS') == 1
h = h.replace('<div class="wrap">', banner + '\n<div class="wrap">', 1)
h = h.replace('<script>\nconst CARRIERS', stub + '<script>\nconst CARRIERS', 1)
h = h.replace('<title>Container Tracking 2026</title>', f'<title>Container Tracking 2026（{snap} 快照）</title>', 1)
open(out, 'w', encoding='utf8').write(h)
print(out, len(data['bls']), 'BL', os.path.getsize(out)//1024, 'KB')
