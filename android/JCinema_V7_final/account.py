import sqlite3, hashlib, secrets, time, json, re, hmac
from pathlib import Path
from http.cookies import SimpleCookie
from datetime import datetime, timezone, timedelta
import os
DB=Path(os.environ.get('DB_PATH',str(Path(__file__).with_name('cinema.sqlite3'))))
DB.parent.mkdir(parents=True,exist_ok=True)
def conn():
 c=sqlite3.connect(DB,timeout=10); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON'); return c
with conn() as c:
 c.executescript('''CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY,email TEXT UNIQUE,nick TEXT,salt TEXT,pw TEXT);CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,uid INTEGER REFERENCES users(id),expires INTEGER);CREATE TABLE IF NOT EXISTS plans(id INTEGER PRIMARY KEY,uid INTEGER REFERENCES users(id),movie TEXT,day TEXT,place TEXT,note TEXT,done INTEGER DEFAULT 0);CREATE TABLE IF NOT EXISTS posts(id INTEGER PRIMARY KEY,uid INTEGER REFERENCES users(id),movie TEXT,title TEXT,rating INTEGER,spoiler TEXT,content TEXT,createdAt INTEGER);CREATE TABLE IF NOT EXISTS replies(id INTEGER PRIMARY KEY,post INTEGER REFERENCES posts(id) ON DELETE CASCADE,uid INTEGER REFERENCES users(id),parent INTEGER REFERENCES replies(id) ON DELETE CASCADE,text TEXT,createdAt INTEGER);CREATE TABLE IF NOT EXISTS visits(day TEXT,visitor TEXT,PRIMARY KEY(day,visitor));CREATE TABLE IF NOT EXISTS prefs(uid INTEGER PRIMARY KEY REFERENCES users(id),genres TEXT);''')
def digest(p,s):return hashlib.pbkdf2_hmac('sha256',p.encode(),bytes.fromhex(s),310000).hex()
def cookie(h,k):
 try:return SimpleCookie(h.headers.get('Cookie',''))[k].value
 except:return ''
def serve(h,path,method):
 if not path.startswith('/api/app/'):return False
 def send(data,status=200,cookies=()):
  h.send_response(status);h.send_header('Content-Type','application/json; charset=utf-8');h.send_header('Cache-Control','no-store')
  for s in cookies:h.send_header('Set-Cookie',s+('; Secure' if os.environ.get('PORT') else ''))
  h.end_headers();h.wfile.write(json.dumps(data,ensure_ascii=False).encode())
 def fail(msg,status=400):send({'error':msg},status)
 try:
  if method=='POST':
   if h.headers.get('Origin') and h.headers['Origin'].split('://',1)[-1]!=h.headers.get('Host'):return fail('잘못된 요청',403) or True
   n=int(h.headers.get('Content-Length','0'))
   if n>30000:return fail('요청이 너무 큽니다',413) or True
   d=json.loads(h.rfile.read(n));
  else:d={}
  def field(k,n=200):return str(d.get(k,'')).strip()[:n]
  with conn() as c:
   now=int(time.time()); token=cookie(h,'jc_session'); user=c.execute('SELECT u.id,u.nick,u.email FROM users u JOIN sessions s ON s.uid=u.id WHERE s.token=? AND s.expires>?',(token,now)).fetchone(); uid=user['id'] if user else None
   action=path.split('/')[-1]
   if method=='GET' and action=='me':send({'user':dict(user) if user else None});return True
   if method=='GET' and action=='visits':
    v=cookie(h,'jc_visitor');v=v if re.fullmatch('[a-f0-9]{32}',v) else secrets.token_hex(16);day=datetime.now(timezone(timedelta(hours=9))).date().isoformat();c.execute('INSERT OR IGNORE INTO visits VALUES(?,?)',(day,v));send({'today':c.execute('SELECT count(*) FROM visits WHERE day=?',(day,)).fetchone()[0],'total':c.execute('SELECT count(*) FROM visits').fetchone()[0]},cookies=[f'jc_visitor={v}; Path=/; Max-Age=31536000; HttpOnly; SameSite=Lax']);return True
   if method=='POST' and action in ('signup','login'):
    email=field('email',254).lower();pw=str(d.get('password',''));nick=field('nick',20)
    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+',email) or len(pw)>128:return fail('이메일 또는 비밀번호를 확인하세요') or True
    if action=='signup':
     if len(pw)<8 or not nick:return fail('닉네임과 8자 이상 비밀번호가 필요합니다') or True
     salt=secrets.token_hex(16)
     try:uid=c.execute('INSERT INTO users(email,nick,salt,pw) VALUES(?,?,?,?)',(email,nick,salt,digest(pw,salt))).lastrowid
     except sqlite3.IntegrityError:return fail('이미 가입된 이메일입니다',409) or True
    else:
     row=c.execute('SELECT * FROM users WHERE email=?',(email,)).fetchone()
     if not row or not hmac.compare_digest(row['pw'],digest(pw,row['salt'])):return fail('이메일 또는 비밀번호가 일치하지 않습니다',401) or True
     uid=row['id']
    c.execute('DELETE FROM sessions WHERE token=? OR expires<=?',(token,now));token=secrets.token_hex(32);c.execute('INSERT INTO sessions VALUES(?,?,?)',(token,uid,now+604800));c.commit();send({'user':dict(c.execute('SELECT id,nick,email FROM users WHERE id=?',(uid,)).fetchone())},cookies=[f'jc_session={token}; Path=/; Max-Age=604800; HttpOnly; SameSite=Lax']);return True
   if method=='GET' and action=='posts':
    posts=[dict(r) for r in c.execute('SELECT p.*,u.nick author FROM posts p JOIN users u ON u.id=p.uid ORDER BY p.id DESC LIMIT 100')];
    for p in posts:p['replies']=[dict(r) for r in c.execute('SELECT r.*,u.nick author FROM replies r JOIN users u ON r.uid=u.id WHERE post=? ORDER BY r.id',(p['id'],))]
    send(posts);return True
   if not uid:return fail('로그인 후 이용하세요',401) or True
   if method=='GET' and action=='plans':send([dict(r) for r in c.execute('SELECT * FROM plans WHERE uid=? ORDER BY day,id',(uid,))]);return True
   if method=='GET' and action=='prefs':
    r=c.execute('SELECT genres FROM prefs WHERE uid=?',(uid,)).fetchone();send(json.loads(r[0]) if r else []);return True
   if method!='POST':return fail('지원하지 않는 요청',405) or True
   if action=='logout':c.execute('DELETE FROM sessions WHERE token=?',(token,));send({},cookies=['jc_session=; Path=/; Max-Age=0; HttpOnly; SameSite=Lax']);return True
   if action=='prefs':
    g=d.get('genres',[]);assert isinstance(g,list);c.execute('INSERT OR REPLACE INTO prefs VALUES(?,?)',(uid,json.dumps([str(x)[:30] for x in g[:18]])))
   elif action=='plan':
    day=field('day',10);datetime.strptime(day,'%Y-%m-%d');movie=field('movie');assert movie;c.execute('INSERT INTO plans(uid,movie,day,place,note) VALUES(?,?,?,?,?)',(uid,movie,day,field('place'),field('note',500)))
   elif action in ('plan-delete','plan-done'):
    c.execute('DELETE FROM plans WHERE id=? AND uid=?' if action=='plan-delete' else 'UPDATE plans SET done=1-done WHERE id=? AND uid=?',(int(d['id']),uid))
   elif action=='post':
    movie,title,content=field('movie'),field('title'),field('content',1000);rating=int(d['rating']);assert movie and title and content and 1<=rating<=5;c.execute('INSERT INTO posts(uid,movie,title,rating,spoiler,content,createdAt) VALUES(?,?,?,?,?,?,?)',(uid,movie,title,rating,'yes' if d.get('spoiler')=='yes' else 'no',content,now*1000))
   elif action=='reply':
    post=int(d['post']);parent=d.get('parent');txt=field('text',500);assert txt
    if parent:assert c.execute('SELECT 1 FROM replies WHERE id=? AND post=?',(parent,post)).fetchone()
    c.execute('INSERT INTO replies(post,uid,parent,text,createdAt) VALUES(?,?,?,?,?)',(post,uid,parent,txt,now*1000))
   elif action in ('post-delete','reply-delete'):c.execute('DELETE FROM '+('posts' if action=='post-delete' else 'replies')+' WHERE id=? AND uid=?',(int(d['id']),uid))
   else:return fail('없는 기능',404) or True
   c.commit();send({'ok':True});return True
 except (ValueError,KeyError,AssertionError,TypeError,sqlite3.IntegrityError):fail('입력 정보를 확인하세요');return True
 except Exception:fail('서버 오류',500);return True
