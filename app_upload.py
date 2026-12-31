import sqlite3, os, time
from flask import Flask, request, session, redirect, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import timedelta
app = Flask(__name__)
app.secret_key = "SND-9f8e7d6c5b4a-2026-قوي-جدا"
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(days=365)
app.config["UPLOAD_FOLDER"] = "uploads"
os.makedirs("uploads", exist_ok=True)
ADMIN_USER = "snd"
ADMIN_PHONE = "01000000000"
SITE_NAME = "SND Chat"
BANNED = ["كس", "احا", "زفت", "خول", "عرص", "متناك", "شرموط", "كلب", "حمار"]
def db():
    d = sqlite3.connect("site.db")
    d.row_factory = sqlite3.Row
    return d
def init():
    d = db()
    d.execute("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE, phone TEXT, password TEXT, ip TEXT, warned INT DEFAULT 0, banned_until REAL DEFAULT 0, status TEXT DEFAULT 'active', created REAL)")
    d.execute("CREATE TABLE IF NOT EXISTS friends(id INTEGER PRIMARY KEY, user1 TEXT, user2 TEXT)")
    d.execute("CREATE TABLE IF NOT EXISTS messages(id INTEGER PRIMARY KEY, sender TEXT, receiver TEXT, text TEXT, img TEXT, time REAL)")
    d.execute("CREATE TABLE IF NOT EXISTS swears(username TEXT PRIMARY KEY, count INT DEFAULT 0, last10 REAL DEFAULT 0, burst INT DEFAULT 0)")
    # لو الجدول قديم، ضيف الاعمدة الناقصة من غير ما تمسح حد
    for col, typ in [("phone","TEXT"),("warned","INT DEFAULT 0"),("banned_until","REAL DEFAULT 0"),("status","TEXT DEFAULT 'active'"),("ip","TEXT"),("created","REAL")]:
        try: d.execute(f"ALTER TABLE users ADD COLUMN {col} {typ}")
        except: pass
    d.commit()
    if not d.execute("SELECT * FROM users WHERE username=?", (ADMIN_USER,)).fetchone():
        d.execute("INSERT INTO users(username,phone,password,ip,status,created) VALUES(?,?,?,?,?,?)", (ADMIN_USER, ADMIN_PHONE, generate_password_hash("123456"), "admin", "active", time.time()))
        d.commit()
init()
login_try = {}
def get_user(): return session.get("username")
def is_banned(u):
    d=db(); r=d.execute("SELECT * FROM users WHERE username=?", (u,)).fetchone()
    if r and r["banned_until"] and r["banned_until"] > time.time(): return True, r
    return False, r
def check_swear(username, text):
    d=db(); c=sum(text.count(w) for w in BANNED if w in text)
    if c==0: return text
    for w in BANNED: text=text.replace(w, "***")
    r=d.execute("SELECT * FROM swears WHERE username=?", (username,)).fetchone()
    total=(r["count"] if r else 0)+c; now=time.time()
    burst=c
    if r and now - r["last10"] < 60: burst=r["burst"]+c
    d.execute("INSERT OR REPLACE INTO swears VALUES(?,?,?,?)", (username, total, now, burst))
    if burst>=10 and total<500: d.execute("UPDATE users SET banned_until=?, warned=warned+1, status='قيد المراجعة' WHERE username=?", (now+300, username))
    if total>=500: d.execute("UPDATE users SET banned_until=?, status='محظور 48 ساعة' WHERE username=?", (now+48*3600, username))
    d.commit(); return text
CSS="""<link rel="manifest" href="/manifest.json"><meta name="theme-color" content="#075e54"><meta name="viewport" content="width=device-width, initial-scale=1"><style>*{box-sizing:border-box;font-family:sans-serif} body{margin:0;background:#ece5dd}.top{background:#075e54;color:#fff;padding:12px;display:flex;justify-content:space-between;align-items:center}.top a{color:#fff;text-decoration:none;margin:0 6px}.wrap{display:flex;height:calc(100vh - 50px)} .side{width:32%;background:#fff;border-right:1px solid #ddd;overflow:auto}.chat{flex:1;display:flex;flex-direction:column;background:#ece5dd}.msg{max-width:75%;padding:8px 12px;margin:6px;border-radius:10px;background:#fff}.me{background:#dcf8c6;align-self:flex-end}.box{padding:10px;background:#f0f0f0;display:flex;gap:6px} .box input{flex:1;padding:12px;border-radius:20px;border:1px solid #ccc}button{background:#25d366;border:none;padding:10px 16px;border-radius:20px;font-weight:bold;cursor:pointer}input,select{padding:10px;width:100%;margin:6px 0;border-radius:8px;border:1px solid #ccc}.card{background:#fff;max-width:400px;margin:40px auto;padding:20px;border-radius:12px}</style>"""
def header():
    u=get_user(); al='<a href="/admin">الادمن</a>' if u==ADMIN_USER else ''
    return f'<div class="top"><b>{SITE_NAME}</b><div><span>{u or ""}</span> {al} <a href="/settings">الاعدادات</a> <a href="/logout">خروج</a></div></div>'
@app.route("/")
def home():
    u=get_user()
    if not u: return redirect("/login")
    banned,row=is_banned(u)
    if banned: return f"{CSS}<div class='card'><h3>حسابك محظور مؤقتا</h3><p>حالتك: {row['status']}</p><p>كلم الادمن على {ADMIN_PHONE}</p><a href='/logout'>خروج</a></div>"
    d=db(); fr=d.execute("SELECT * FROM friends WHERE user1=? OR user2=?", (u,u)).fetchall()
    friends=[]
    for f in fr: friends.append(f["user2"] if f["user1"]==u else f["user1"])
    cur=request.args.get("to") or (friends[0] if friends else "")
    msgs=[]
    if cur: msgs=d.execute("SELECT * FROM messages WHERE (sender=? AND receiver=?) OR (sender=? AND receiver=?) ORDER BY time", (u,cur,cur,u)).fetchall()
    flist="".join([f"<a href='/?to={f}' style='display:block;padding:12px;border-bottom:1px solid #eee;text-decoration:none;color:#000'>👤 {f}</a>" for f in friends]) or "<p style='padding:12px'>مفيش اصدقاء لسه، ضيف صديق بالاسم</p>"
    mhtml=""
    for m in msgs:
        cls="me" if m["sender"]==u else ""
        img=f"<br><img src='/uploads/{m['img']}' style='max-width:150px;border-radius:8px'>" if m["img"] else ""
        mhtml+=f"<div class='msg {cls}'><b>{m['sender']}</b><br>{m['text']}{img}</div>"
    return f"""{CSS}{header()}<div class='wrap'><div class='side'><form action='/addfriend' method='post' style='padding:10px'><input name='name' placeholder='اكتب اسم الصديق بالظبط'><button>اضافة صديق +</button></form><hr>{flist}</div><div class='chat'><div style='padding:10px;background:#fff;border-bottom:1px solid #ddd'><b>{cur or 'اختار صديق'}</b></div><div style='flex:1;overflow:auto;padding:10px;display:flex;flex-direction:column'>{mhtml}</div><form class='box' action='/send' method='post' enctype='multipart/form-data'><input type='hidden' name='to' value='{cur}'><input name='text' placeholder='اكتب رسالة...' autocomplete='off'><input type='file' name='img' accept='image/*' style='width:120px'><button>ارسال ➤</button></form></div></div><meta http-equiv='refresh' content='15'>"""
@app.route("/addfriend", methods=["POST"])
def addfriend():
    u=get_user(); name=request.form.get("name","").strip(); d=db()
    if not d.execute("SELECT * FROM users WHERE username=?", (name,)).fetchone(): return "الاسم ده مش موجود! <a href='/'>رجوع</a>"
    if name==u: return "مينفعش تضيف نفسك <a href='/'>رجوع</a>"
    if d.execute("SELECT * FROM friends WHERE (user1=? AND user2=?) OR (user1=? AND user2=?)", (u,name,name,u)).fetchone(): return redirect(f"/?to={name}")
    d.execute("INSERT INTO friends(user1,user2) VALUES(?,?)", (u,name)); d.commit(); return redirect(f"/?to={name}")
@app.route("/send", methods=["POST"])
def send():
    u=get_user(); banned,_=is_banned(u)
    if banned: return redirect("/")
    to=request.form.get("to",""); txt=request.form.get("text","").strip(); imgname=""
    f=request.files.get("img")
    if f and f.filename:
        imgname=f"{int(time.time())}_{secure_filename(f.filename)}"; f.save(os.path.join(app.config["UPLOAD_FOLDER"], imgname))
    if txt:
        txt=check_swear(u, txt); d=db(); d.execute("INSERT INTO messages(sender,receiver,text,img,time) VALUES(?,?,?,?,?)", (u,to,txt,imgname,time.time())); d.commit()
    elif imgname:
        d=db(); d.execute("INSERT INTO messages(sender,receiver,text,img,time) VALUES(?,?,?,?,?)", (u,to,"📷 صورة",imgname,time.time())); d.commit()
    return redirect(f"/?to={to}")
@app.route("/uploads/<f>")
def up(f): return send_from_directory(app.config["UPLOAD_FOLDER"], f)
@app.route("/register", methods=["GET","POST"])
def reg():
    if request.method=="POST":
        u=request.form.get("username","").strip(); ph=request.form.get("phone","").strip(); pw=request.form.get("password",""); ip=request.remote_addr or "x"; d=db()
        if d.execute("SELECT * FROM users WHERE username=?", (u,)).fetchone(): return "الاسم ده متاخد، اختار اسم تاني <a href='/register'>رجوع</a>"
        cnt=d.execute("SELECT COUNT(*) c FROM users WHERE ip=?", (ip,)).fetchone()["c"]
        if cnt>=2: return "وصلت للحد الاقصى: 2 حساب بس من نفس الجهاز <a href='/login'>دخول</a>"
        if len(u)<3 or len(pw)<4: return "الاسم 3 حروف والباسورد 4 على الاقل <a href='/register'>رجوع</a>"
        d.execute("INSERT INTO users(username,phone,password,ip,created) VALUES(?,?,?,?,?)", (u,ph,generate_password_hash(pw),ip,time.time())); d.commit()
        session.permanent=True; session["username"]=u; return redirect("/")
    return f"{CSS}<div class='card'><h2>حساب جديد - {SITE_NAME}</h2><form method='post'><input name='username' placeholder='اسم مختلف ومميز'><input name='phone' placeholder='رقم موبايلك'><input name='password' type='password' placeholder='كلمة السر'><button>اعمل حساب</button></form><p><a href='/login'>عندك حساب؟ دخول</a></p></div>"
@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        u=request.form.get("username","").strip()
        pw=request.form.get("password","")
        ip2=request.remote_addr or "x"
        if login_try.get(ip2,0) >= 5:
            return "محاولات كتير، استنى 10 دقايق <a href='/login'>حاول تاني</a>"
        d=db()
        rr=d.execute("SELECT * FROM users WHERE username=?", (u,)).fetchone()
        if rr and check_password_hash(rr["password"], pw):
            login_try[ip2]=0
            session.permanent=True
            session["username"]=u
            return redirect("/")
        login_try[ip2]=login_try.get(ip2,0)+1
        return "اسم او باسورد غلط <a href='/login'>حاول تاني</a>"
    return f"{CSS}<div class='card'><h2>دخول</h2><form method='post'><input name='username' placeholder='اسمك'><input name='password' type='password' placeholder='كلمة السر'><button>دخول</button></form><p><a href='/register'>اعمل حساب جديد</a></p></div>"
@app.route("/settings")
def settings():
    u=get_user()
    if not u: return redirect("/login")
    d=db(); r=d.execute("SELECT * FROM users WHERE username=?", (u,)).fetchone()
    return f"{CSS}{header()}<div class='card'><h2>الاعدادات</h2><p>اسمك: {u}</p><p>رقمك: {r['phone']}</p><p>حالتك: {r['status']}</p><p>تحذيرات: {r['warned']}</p><p>رقم الادمن: {ADMIN_PHONE}</p><br><a href='/logout' style='background:#ff4444;color:#fff;padding:12px;border-radius:8px;text-decoration:none'>تسجيل خروج</a><br><br><a href='/'>رجوع</a></div>"
@app.route("/admin")
def admin():
    u=get_user()
    if u!=ADMIN_USER: return "مش انت الادمن <a href='/'>رجوع</a>"
    d=db(); users=d.execute("SELECT * FROM users ORDER BY created DESC").fetchall(); sw=d.execute("SELECT * FROM swears ORDER BY count DESC").fetchall()
    uh=""
    for x in users:
        ban="محظور" if x["banned_until"] and x["banned_until"]>time.time() else "نشط"
        uh+=f"<tr><td>{x['username']}</td><td>{x['phone']}</td><td>{x['status']} / {ban}</td><td>{x['warned']}</td><td><a href='/admin/warn/{x['username']}'>⚠️ تحذير</a> | <a href='/admin/ban/{x['username']}'>🚫 حظر 5د</a> | <a href='/admin/unban/{x['username']}'>✅ فك</a> | <a href='https://wa.me/{x['phone']}'>واتساب</a></td></tr>"
    sh="".join([f"<tr><td>{s['username']}</td><td>{s['count']}</td><td>{s['burst']}</td></tr>" for s in sw])
    return f"""{CSS}{header()}<div style='padding:15px'><h2>لوحة الادمن - {u}</h2><p>رقمك: {ADMIN_PHONE}</p><h3>كل الحسابات</h3><table border=1 cellpadding=8 style='background:#fff;width:100%'><tr><th>الاسم</th><th>الرقم</th><th>الحالة</th><th>تحذيرات</th><th>تحكم</th></tr>{uh}</table><h3>الحسابات المش طبيعية - الشتايم</h3><table border=1 cellpadding=8 style='background:#fff'><tr><th>الاسم</th><th>اجمالي شتايم</th><th>ورا بعض</th></tr>{sh}</table></div>"""
@app.route("/admin/warn/<name>")
def warn(name):
    if get_user()!=ADMIN_USER: return redirect("/")
    d=db(); d.execute("UPDATE users SET warned=warned+1, status='قيد المراجعة' WHERE username=?", (name,)); d.commit(); return redirect("/admin")
@app.route("/admin/ban/<name>")
def ban(name):
    if get_user()!=ADMIN_USER: return redirect("/")
    d=db(); d.execute("UPDATE users SET banned_until=?, status='محظور من الادمن' WHERE username=?", (time.time()+300, name)); d.commit(); return redirect("/admin")
@app.route("/admin/unban/<name>")
def unban(name):
    if get_user()!=ADMIN_USER: return redirect("/")
    d=db(); d.execute("UPDATE users SET banned_until=0, status='active' WHERE username=?", (name,)); d.commit(); return redirect("/admin")
@app.route("/logout")
def logout(): session.clear(); return redirect("/login")
@app.after_request
def fast_cache(r):
    r.headers["Cache-Control"] = "max-age=60"
    return r
@app.after_request
def sec_headers(r):
    r.headers["X-Content-Type-Options"]="nosniff"
    r.headers["X-Frame-Options"]="DENY"
    r.headers["Cache-Control"]="max-age=60"
    return r
@app.route("/manifest.json")
def mani():
    return {"name":"SND Chat","short_name":"SND","start_url":"/","display":"standalone","background_color":"#075e54","theme_color":"#075e54","icons":[{"src":"https://cdn-icons-png.flaticon.com/512/733/733585.png","sizes":"512x512","type":"image/png"}]}
if __name__=="__main__": app.run(host="0.0.0.0", port=5000, threaded=True, use_reloader=False)
