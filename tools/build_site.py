# usage (ตรวจรหัสที่ Apps Script):  python3 build_site.py <page.html> <out.html> <snap.json> --key <KEY base64> --auth <Apps Script web app URL>
# usage (รหัสผ่านในหน้า แบบเดิม): python3 build_site.py <page.html> <out.html> <snap.json> --pw <password>
# v3 (10 ธ.ค. 2569): ปุ่มออกจากระบบ · โหมด --auth = Apps Script ตรวจรหัส ล็อกเครื่องเมื่อผิด 3 ครั้ง แจ้งอีเมลเจ้าของ พร้อมตำแหน่ง (IP + GPS ถ้าอนุญาต)
import sys, os, base64, json, re, argparse
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

ap = argparse.ArgumentParser()
ap.add_argument('page'); ap.add_argument('out'); ap.add_argument('snap', nargs='?')
ap.add_argument('--pw'); ap.add_argument('--key'); ap.add_argument('--auth')
a = ap.parse_args()
server = bool(a.key and a.auth)
if not server and not a.pw: sys.exit('ต้องใส่ --key กับ --auth หรือ --pw')
if server and not re.match(r'^https://script\.google\.com/macros/s/[A-Za-z0-9_-]+/exec$', a.auth): sys.exit('--auth ต้องเป็นลิงก์ Web app ของ Apps Script ที่ลงท้าย /exec')

html = open(a.page, encoding='utf8').read()
m = re.search(r'<script type="application/json" id="ajm-state">(.*?)</script>', html, re.S)
asof = json.loads(m.group(1)).get('asOf', '')
TM = ['ม.ค.','ก.พ.','มี.ค.','เม.ย.','พ.ค.','มิ.ย.','ก.ค.','ส.ค.','ก.ย.','ต.ค.','พ.ย.','ธ.ค.']

snap_th = '–'
if a.snap and os.path.exists(a.snap):
    snap = json.load(open(a.snap, encoding='utf8'))
    tag = '<script type="application/json" id="ajm-biz-snap">' + json.dumps(snap, ensure_ascii=False).replace('<', '\\u003c') + '</script>\n'
    i = html.find('<script id="ajm-app">')
    assert 0 <= i < html.find('/*AJM-APP-START*/')
    html = html[:i] + tag + html[i:]
    mm = re.match(r'(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2})', snap.get('at', ''))
    if mm: snap_th = f'{int(mm[3])} {TM[int(mm[2])-1]} {int(mm[1])+543} {mm[4]}:{mm[5]} น.'

# ปุ่มออกจากระบบ (ใส่ในหน้าที่ถอดรหัสแล้ว ข้างปุ่ม "ตัวใหญ่")
LOGOUT = """<script id="ajm-site-logout">(function(){
var IC='<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4"/><path d="M16 17l5-5-5-5"/><path d="M21 12H9"/></svg>';
function out(){try{sessionStorage.clear()}catch(e){}location.replace(location.href.split('#')[0])}
function mk(fixed){var b=document.createElement('button');b.type='button';b.id='ajmLogout';b.className='tool';b.innerHTML=IC+'ออกจากระบบ';b.title='ออกจากระบบ';b.onclick=out;
if(fixed){b.style.cssText='position:fixed;right:12px;bottom:12px;z-index:9999;display:inline-flex;gap:6px;align-items:center;min-height:44px;padding:0 14px;border-radius:999px;border:0;background:#101B3B;color:#fff;font:inherit;font-weight:600;box-shadow:0 2px 8px rgba(0,0,0,.25)'}return b}
var n=0;function add(){if(document.getElementById('ajmLogout'))return;var t=document.querySelector('.top .tools');if(t){t.appendChild(mk(false));return}if(++n>8&&document.body)document.body.appendChild(mk(true))}
add();setInterval(add,700);
})();</script>"""
j = html.rfind('</body>')
html = html[:j] + LOGOUT + html[j:] if j >= 0 else html + LOGOUT

b64 = lambda x: base64.b64encode(x).decode()
iv = os.urandom(12)
if server:
    key = base64.b64decode(a.key); assert len(key) == 32
    ct = AESGCM(key).encrypt(iv, html.encode('utf8'), None)
    D = {'u': a.auth, 'i': b64(iv), 'c': b64(ct)}
else:
    salt = os.urandom(16); IT = 310000
    key = PBKDF2HMAC(algorithm=hashes.SHA256(), length=32, salt=salt, iterations=IT).derive(a.pw.encode('utf8'))
    ct = AESGCM(key).encrypt(iv, html.encode('utf8'), None)
    D = {'s': b64(salt), 'n': IT, 'i': b64(iv), 'c': b64(ct)}

y, mo, d = map(int, asof.split('-')) if asof else (0, 0, 0)
asof_th = f'{d} {TM[mo-1]} {y+543}' if asof else ''

NOTICE_SERVER = ('<details class="pdpa"><summary>การเก็บข้อมูลเพื่อความปลอดภัย (อ่านก่อนเข้า)</summary>'
 '<p>เพื่อป้องกันข้อมูลของบริษัท ทุกครั้งที่กดเข้าระบบ ระบบจะส่งข้อมูลต่อไปนี้ให้ผู้ดูแลระบบทางอีเมล: เวลา, ชนิดอุปกรณ์และเบราว์เซอร์, '
 'หมายเลข IP และตำแหน่งโดยประมาณ (เมือง/จังหวัด) ที่ได้จาก IP — ระบบส่ง IP ของท่านไปค้นตำแหน่งที่บริการ ipapi.co หรือ ipwho.is ซึ่งอยู่ต่างประเทศ — '
 'และตำแหน่ง GPS เฉพาะเมื่อท่านกด “อนุญาต” ในเบราว์เซอร์ (ไม่อนุญาตก็เข้าระบบได้ตามปกติ)</p>'
 '<p>ใส่รหัสผ่านผิด 3 ครั้ง เครื่องนี้จะถูกล็อกจนกว่าผู้ดูแลระบบจะอนุญาต · ผู้ดูแลระบบเก็บข้อมูลนี้ไว้ไม่เกิน 90 วัน และใช้เพื่อความปลอดภัยของระบบเท่านั้น '
 '· สอบถามหรือขอลบข้อมูลได้ที่ฝ่ายปฏิบัติการ บริษัท อัจจิมาเอ็กซ์เพรส ทรานสปอร์เตชั่น จำกัด</p></details>')

page = """<!doctype html><html lang="th"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow">
<title>AJM : Main Operation Dashboard</title>
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Kanit:ital,wght@0,600;0,700;1,700&family=IBM+Plex+Sans+Thai:wght@400;600&display=swap" rel="stylesheet">
<style>
:root{--navy:#101B3B;--pink:#E5177B;--pink2:#FF4FA0;--ink:#141A2E;--muted:#585D6E;--line:#DCD9E0;--bg:#F5F4F6}
*{box-sizing:border-box}html,body{margin:0;min-height:100%;background:var(--bg);color:var(--ink);font-family:"IBM Plex Sans Thai","Noto Sans Thai",system-ui,sans-serif}
.top{background:linear-gradient(135deg,#101B3B,#080E24);color:#fff;padding:28px 16px 30px;position:relative}
.top:after{content:"";position:absolute;left:0;right:0;bottom:0;height:5px;background:repeating-linear-gradient(90deg,var(--pink) 0 28px,var(--pink2) 28px 56px)}
.in{max-width:420px;margin:0 auto}.logo{width:92px;display:block;margin-bottom:10px}
.co{font-size:12px;letter-spacing:.06em;opacity:.85}h1{font-family:Kanit,sans-serif;font-size:26px;margin:4px 0 0;line-height:1.25}
.card{max-width:420px;margin:22px auto 40px;background:#fff;border:1px solid var(--line);border-radius:16px;padding:20px 18px;margin-left:16px;margin-right:16px}
@media(min-width:452px){.card{margin-left:auto;margin-right:auto}}
label{display:block;font-weight:600;margin-bottom:6px}
input[type=password]{width:100%;min-height:50px;border:1.5px solid var(--line);border-radius:12px;padding:0 14px;font:inherit;font-size:17px;color:var(--ink);background:#fff}
input[type=password]:focus{outline:3px solid var(--pink);outline-offset:1px}
button{width:100%;min-height:52px;margin-top:14px;border:0;border-radius:12px;background:var(--navy);color:#fff;font-family:Kanit,sans-serif;font-weight:600;font-size:18px;cursor:pointer}
button:disabled{opacity:.6}.err{color:#B4372B;font-weight:600;min-height:1.4em;margin-top:10px;line-height:1.5}.note{color:var(--muted);font-size:13px;margin-top:6px;line-height:1.5}
.lockbox{display:none;background:#FBEAE8;border:1.5px solid #B4372B;border-radius:12px;padding:14px;margin-top:4px;line-height:1.6}.lockbox b{color:#B4372B}
.pdpa{margin-top:14px;font-size:13px;color:var(--muted);line-height:1.6}.pdpa summary{cursor:pointer;font-weight:600;color:var(--ink);min-height:32px}.pdpa p{margin:6px 0}
</style></head><body>
<div class="top"><div class="in"><svg class="logo" viewBox="0 0 300 120" aria-label="AJM"><polygon points="30,10 42,10 12,110 0,110" fill="#fff"/><polygon points="52,10 74,10 44,110 22,110" fill="#fff"/><polygon points="84,10 300,10 270,110 54,110" fill="#FF4FA0"/><text x="177" y="89" text-anchor="middle" font-family="Kanit,sans-serif" font-style="italic" font-weight="700" font-size="80" fill="#101B3B">AJM</text></svg>
<div class="co">บริษัท อัจจิมาเอ็กซ์เพรส ทรานสปอร์เตชั่น จำกัด</div><h1>Main Operation Dashboard</h1></div></div>
<form class="card" id="f" autocomplete="off">
<div class="lockbox" id="lk" role="alert"></div>
<div id="fw"><label for="pw">รหัสผ่าน</label><input id="pw" type="password" autocomplete="off" required>
<button id="go" type="submit">เข้าดูข้อมูล</button></div><div class="err" id="err" role="alert"></div>
<div class="note">ฉบับดูอย่างเดียว · ต้องใส่รหัสผ่านทุกครั้ง · ข้อมูลรถ ณ __ASOF__ · ข้อมูลงานและการเงิน ณ __SNAP__</div>__NOTICE__</form>
<script>
(function(){
var D=__D__,MODE="__MODE__";
var b64=function(s){var r=atob(s),a=new Uint8Array(r.length);for(var k=0;k<r.length;k++)a[k]=r.charCodeAt(k);return a};
try{localStorage.removeItem('ajm-site-pw')}catch(e){}
var f=document.getElementById('f'),pw=document.getElementById('pw'),err=document.getElementById('err'),go=document.getElementById('go'),lk=document.getElementById('lk'),fw=document.getElementById('fw');
function busy(on,t){go.disabled=on;go.textContent=on?(t||'กำลังเปิด…'):'เข้าดูข้อมูล'}
function show(h){document.open();document.write(h);document.close()}
function lockUI(msg){lk.innerHTML=msg;lk.style.display='block';fw.style.display='none';err.textContent=''}
if(!window.crypto||!crypto.subtle){err.textContent='เบราว์เซอร์นี้เปิดไม่ได้ ลองเปิดด้วย Chrome หรือ Safari';go.disabled=true;return}
function decWithKey(key){return crypto.subtle.decrypt({name:'AES-GCM',iv:b64(D.i)},key,b64(D.c)).then(function(pt){return new TextDecoder().decode(pt)})}
if(MODE==='pw'){
  f.addEventListener('submit',function(e){e.preventDefault();var v=pw.value;if(!v)return;busy(true);err.textContent='';
    var enc=new TextEncoder();
    crypto.subtle.importKey('raw',enc.encode(v),'PBKDF2',false,['deriveKey']).then(function(k){
      return crypto.subtle.deriveKey({name:'PBKDF2',salt:b64(D.s),iterations:D.n,hash:'SHA-256'},k,{name:'AES-GCM',length:256},false,['decrypt'])
    }).then(decWithKey).then(function(h){pw.value='';show(h)},function(){busy(false);err.textContent='รหัสผ่านไม่ถูกต้อง';pw.select()});
  });
  return;
}
// โหมดตรวจรหัสที่ Apps Script
var dev='';
try{dev=localStorage.getItem('ajm-dev')||''}catch(e){}
if(!/^[a-zA-Z0-9-]{8,40}$/.test(dev)){
  dev=(crypto.randomUUID?crypto.randomUUID():Array.prototype.map.call(crypto.getRandomValues(new Uint8Array(16)),function(x){return('0'+x.toString(16)).slice(-2)}).join(''));
  try{localStorage.setItem('ajm-dev',dev)}catch(e){}
}
var LOCKMSG='<b>เครื่องนี้ถูกล็อกแล้ว</b><br>เพราะใส่รหัสผ่านผิด 3 ครั้ง ระบบแจ้งผู้ดูแลระบบแล้ว<br>ถ้าต้องการใช้งาน ติดต่อผู้ดูแลระบบให้กดอนุญาต แล้วโหลดหน้านี้ใหม่';
var DOWNMSG='<b>ระบบปิดรับการเข้าจากเครื่องใหม่ชั่วคราว</b><br>เพราะมีการใส่รหัสผิดหลายครั้ง ระบบแจ้งผู้ดูแลระบบแล้ว<br>ติดต่อผู้ดูแลระบบ แล้วโหลดหน้านี้ใหม่';
function within(p,ms,fb){return Promise.race([p,new Promise(function(r){setTimeout(function(){r(fb)},ms)})])}
function getJ(u){return fetch(u,{cache:'no-store'}).then(function(r){if(!r.ok)throw 0;return r.json()})}
function ipGeo(){
  return getJ('https://ipapi.co/json/').then(function(j){if(j.error)throw 0;return{ip:j.ip,city:j.city,region:j.region,country:j.country_name,org:j.org,lat:j.latitude,lon:j.longitude}})
   .catch(function(){return getJ('https://ipwho.is/').then(function(j){if(j.success===false)throw 0;return{ip:j.ip,city:j.city,region:j.region,country:j.country,org:(j.connection||{}).isp,lat:j.latitude,lon:j.longitude}})})
   .catch(function(){return null});
}
function gps(){
  return new Promise(function(res){
    if(!navigator.geolocation){res({note:'unavailable'});return}
    navigator.geolocation.getCurrentPosition(function(p){res({lat:p.coords.latitude,lon:p.coords.longitude,acc:p.coords.accuracy})},
      function(e){res({note:e.code===1?'denied':e.code===3?'timeout':'unavailable'})},{enableHighAccuracy:true,timeout:12000,maximumAge:60000});
  });
}
f.addEventListener('submit',function(e){e.preventDefault();var v=pw.value;if(!v)return;busy(true,'กำลังตรวจรหัส…');err.textContent='';
  Promise.all([within(ipGeo(),4000,null),within(gps(),15000,{note:'timeout'})]).then(function(r){
    var g=r[1]||{};
    return fetch(D.u,{method:'POST',body:JSON.stringify({a:'login',dev:dev,pw:v,ua:navigator.userAgent,geo:r[0],gps:(g.lat!=null?g:null),gpsNote:g.note||''})}).then(function(x){return x.json()});
  }).then(function(j){
    if(j.ok&&j.key){busy(true);return crypto.subtle.importKey('raw',b64(j.key),'AES-GCM',false,['decrypt']).then(decWithKey).then(function(h){pw.value='';show(h)})}
    busy(false);pw.value='';
    if(j.locked){lockUI(LOCKMSG);return}
    if(j.down){lockUI(DOWNMSG);return}
    if(j.left!=null){err.textContent='รหัสผ่านไม่ถูกต้อง · ลองได้อีก '+j.left+' ครั้ง ถ้าผิดครบ เครื่องนี้จะถูกล็อก';pw.focus();return}
    err.textContent='ระบบตรวจรหัสไม่ว่าง ลองใหม่อีกครั้ง';
  }).catch(function(){busy(false);err.textContent='ติดต่อระบบตรวจรหัสไม่ได้ ตรวจอินเทอร์เน็ตแล้วลองใหม่อีกครั้ง'});
});
})();
</script></body></html>"""
page = (page.replace('__D__', json.dumps(D)).replace('__MODE__', 'auth' if server else 'pw')
        .replace('__ASOF__', asof_th).replace('__SNAP__', snap_th).replace('__NOTICE__', NOTICE_SERVER if server else ''))
open(a.out, 'w', encoding='utf8').write(page)
print(a.out, len(page), 'mode=' + ('auth' if server else 'pw'))
