# app.py
from flask import Flask, render_template_string, request, redirect, session, jsonify, url_for
import mysql.connector
from collections import defaultdict

app = Flask(__name__)
app.secret_key = "abcd"

# ----- MySQL connection: UPDATE THESE CREDENTIALS BEFORE RUNNING -----
DB_CONFIG = {
    "host": "",
    "user": "root",
    "password": "Jananii@Harinii27",  # replace with your MySQL root password
    "database": "voting",
    "raise_on_warnings": True
}
# --------------------------------------------------------------------

def get_db():
    # create a new connection per request to avoid stale connection problems
    conn = mysql.connector.connect(**DB_CONFIG)
    return conn

# ----------------------------
# Templates (inlined)
# ----------------------------
login_tpl = """<!doctype html>
<html>
<head>
<meta charset="utf-8">
<title>SCARDS Election 2025 — Login</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700&display=swap" rel="stylesheet">
<style>
  html,body{height:100%;margin:0;background:#02030a;color:#e6fbff;font-family:Orbitron,monospace;overflow:hidden}
  canvas{position:fixed;inset:0;z-index:0}
  .card{position:relative;z-index:2;max-width:380px;margin:6vh auto;background:rgba(6,10,20,0.78);padding:26px;border-radius:12px;box-shadow:0 10px 40px rgba(0,0,0,0.6);text-align:center}
  h1{margin:0 0 8px;font-size:22px;background:linear-gradient(90deg,#00f5ff,#7affc2);-webkit-background-clip:text;-webkit-text-fill-color:transparent}
  input,select{width:100%;padding:10px;margin:10px 0;border-radius:8px;border:1px solid rgba(255,255,255,0.06);background:rgba(255,255,255,0.02);color:#e6fbff}
  button{width:100%;padding:10px;margin-top:8px;border-radius:8px;border:none;background:linear-gradient(90deg,#00f5ff,#7affc2);color:#022;font-weight:700;cursor:pointer}
  .hint{font-size:0.85rem;color:#9bd7d0;margin-top:8px}
  .msg{color:#ff9b9b;margin-top:8px}
  a.link{color:#9be3da;text-decoration:none;font-size:0.9rem}
</style>
</head>
<body>
<canvas id="bg"></canvas>
<div class="card">
  <h1>SCARDS ELECTION 2025</h1>
  <form method="post">
    <select name="role" id="role" onchange="togglePlaceholder()">
      <option value="student">Student (Roll No)</option>
      <option value="teacher">Teacher (Name)</option>
      <option value="admin">Admin</option>
    </select>
    <input name="identifier" id="identifier" placeholder="Roll No" required />
    <input name="password" type="password" placeholder="Password" required />
    <button type="submit">Login</button>
  </form>
  {% if msg %}
    <div class="msg">{{ msg }}</div>
  {% endif %}
  <div class="hint">Students use Roll No + password. Teachers use Name + password. Admins use username + password.</div>
</div>

<script>
const canvas = document.getElementById('bg'), ctx = canvas.getContext('2d');
function resize(){canvas.width=innerWidth; canvas.height=innerHeight;}
window.addEventListener('resize', resize); resize();
const N = Math.max(60, Math.floor((canvas.width*canvas.height)/120000));
let nodes = Array.from({length:N}, ()=>{
  return {x: Math.random()*canvas.width, y: Math.random()*canvas.height,
          vx: (Math.random()-0.5)*0.7, vy: (Math.random()-0.5)*0.7};
});
function step(){
  ctx.clearRect(0,0,canvas.width,canvas.height);
  let g = ctx.createRadialGradient(canvas.width/2, canvas.height/2, 0, canvas.width/2, canvas.height/2, Math.max(canvas.width,canvas.height));
  g.addColorStop(0, 'rgba(0,249,255,0.03)'); g.addColorStop(1, 'rgba(0,0,0,0)');
  ctx.fillStyle = g; ctx.fillRect(0,0,canvas.width,canvas.height);
  for(let p of nodes){ p.x+=p.vx; p.y+=p.vy; if(p.x<0||p.x>canvas.width) p.vx*=-1; if(p.y<0||p.y>canvas.height) p.vy*=-1; }
  for(let i=0;i<nodes.length;i++){
    for(let j=i+1;j<nodes.length;j++){
      let a=nodes[i], b=nodes[j]; let dx=a.x-b.x, dy=a.y-b.y, d2=dx*dx+dy*dy;
      if(d2 < 120*120){
        let alpha = 0.35*(1 - d2/(120*120));
        ctx.strokeStyle = 'rgba(0,229,255,'+alpha+')'; ctx.lineWidth = 1;
        ctx.beginPath(); ctx.moveTo(a.x,a.y); ctx.lineTo(b.x,b.y); ctx.stroke();
      }
    }
  }
  for(let p of nodes){ ctx.beginPath(); ctx.arc(p.x,p.y,1.6,0,Math.PI*2); ctx.fillStyle='rgba(124,255,178,0.9)'; ctx.fill(); }
  requestAnimationFrame(step);
}
step();
function togglePlaceholder(){
  const r = document.getElementById('role').value;
  document.getElementById('identifier').placeholder = (r === 'student' ? 'Roll No (e.g. S101)' : (r === 'teacher' ? 'Teacher Name (e.g. T_John)' : 'Admin username'));
}
</script>
</body>
</html>
"""

vote_tpl = """<!doctype html>
<html>
<head>
<meta charset="utf-8">
<title>SCARDS Election 2025 — Vote</title>
<meta name="viewport" content="width=device-width,initial-scale=1">
<link href="https://fonts.googleapis.com/css2?family=Orbitron:wght@400;700&display=swap" rel="stylesheet">
<style>
  html,body{margin:0;background:#02030a;color:#e6fbff;font-family:Orbitron,monospace}
  header{padding:18px;text-align:center}
  h1{margin:0;font-size:22px;background:linear-gradient(90deg,#00f5ff,#7affc2);-webkit-background-clip:text;-webkit-text-fill-color:transparent}
  .container{display:flex;justify-content:center;padding:18px}
  .card{background:rgba(6,10,20,0.86);padding:18px;border-radius:12px;max-width:980px;width:92%}
  .post{border:1px solid rgba(0,255,255,0.06);padding:12px;margin:12px 0;border-radius:8px}
  label{display:flex;align-items:center;padding:8px;border-radius:6px;cursor:pointer}
  input[type=radio]{margin-right:12px;transform:scale(1.15)}
  .actions{text-align:right;margin-top:12px}
  button{padding:10px 16px;border-radius:8px;border:none;background:linear-gradient(90deg,#00f5ff,#7affc2);color:#022;cursor:pointer;font-weight:700}
  .link{font-size:0.9rem;margin-right:12px;color:#9be3da;text-decoration:none}
</style>
</head>
<body>
<header>
  <h1>SCARDS ELECTION 2025 — Ballot</h1>
  <div style="margin-top:6px;color:#9bd7d0">Role: <strong>{{ role }}</strong></div>
</header>

<div class="container">
  <div class="card">
    <form method="post" id="ballotForm">
      {% for post, candidates in grouped.items() %}
        <div class="post">
          <h3>{{ post }}</h3>
          {% for cand in candidates %}
            <label>
              <input type="radio" name="{{ post }}" value="{{ cand['id'] }}" {% if loop.index == 1 %}checked{% endif %}>
              {{ cand['name'] }}
            </label>
          {% endfor %}
        </div>
      {% endfor %}

      <div class="actions">
        <a class="link" href="{{ url_for('logout') }}">Logout</a>
        <button type="submit">Submit Final Vote</button>
      </div>
    </form>
  </div>
</div>

<script>
document.getElementById('ballotForm').addEventListener('submit', function(e){
  // optional confirm
  if(!confirm('Are you sure? Submitting final vote will lock your account and you cannot login again.')) {
    e.preventDefault();
  }
});
</script>
</body>
</html>
"""

admin_login_tpl = """<!doctype html>
<html><head><meta charset="utf-8"><title>Admin Login</title>
<style>body{font-family:Arial;background:#071126;color:#e6fbff;display:flex;align-items:center;justify-content:center;height:100vh}.box{background:#0b1722;padding:20px;border-radius:8px}</style>
</head><body>
<div class="box">
  <h2>Admin Login</h2>
  <form method="post">
    <input name="username" placeholder="Admin username" required><br><br>
    <input name="password" placeholder="Admin password" required><br><br>
    <button type="submit">Login</button>
  </form>
  {% if msg %}<div style="color:#ff9b9b;margin-top:8px">{{ msg }}</div>{% endif %}
</div>
</body></html>
"""

results_tpl = """<!doctype html>
<html><head><meta charset="utf-8"><title>Results — SCARDS</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<style>body{background:#02030a;color:#e6fbff;font-family:Arial;padding:18px} header{display:flex;justify-content:space-between;align-items:center} h1{margin:0} .grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:18px;margin-top:18px} .card{background:rgba(6,10,20,0.85);padding:12px;border-radius:8px} a{color:#9be3da;text-decoration:none}</style>
</head><body>
<header>
  <h1>SCARDS Election 2025 — Live Results</h1>
  <div><a href="{{ url_for('logout') }}">Logout</a></div>
</header>
<div style="margin-top:12px;color:#9bd7d0">Reload to refresh. API also available at <code>/api/results</code>.</div>
<div id="charts" class="grid"></div>
<script>
async function loadData(){
  const res = await fetch('/api/results');
  const d = await res.json();
  const container = document.getElementById('charts'); container.innerHTML = '';
  for(const post of Object.keys(d)){
    const arr = d[post];
    const card = document.createElement('div'); card.className='card';
    const title = document.createElement('h3'); title.textContent = post; card.appendChild(title);
    const canvas = document.createElement('canvas'); card.appendChild(canvas);
    container.appendChild(card);
    const labels = arr.map(x=>x.name);
    const votes = arr.map(x=>x.votes);
    new Chart(canvas.getContext('2d'), {
      type:'bar',
      data: { labels, datasets: [{ label: 'Weighted votes', data: votes, backgroundColor: 'rgba(0,229,255,0.6)' }] },
      options: { responsive:true, maintainAspectRatio:false, scales:{ y: { beginAtZero:true, ticks:{precision:0} } } }
    });
    canvas.style.height = '260px';
  }
}
loadData();
</script>
</body></html>
"""

# ----------------------------
# Routes
# ----------------------------
@app.route("/", methods=["GET","POST"])
def login():
    msg = None
    if request.method == "POST":
        role = request.form.get("role")
        identifier = request.form.get("identifier","").strip()
        password = request.form.get("password","").strip()
        conn = get_db()
        cur = conn.cursor(dictionary=True)
        try:
            # look up user by identifier and role
            cur.execute("SELECT * FROM users WHERE identifier=%s AND role=%s", (identifier, role))
            user = cur.fetchone()
            if not user:
                msg = "Invalid credentials (no such user/role)."
            else:
                if user.get("password") != password:
                    msg = "Invalid credentials (wrong password)."
                else:
                    if user.get("has_voted"):
                        msg = "You have already voted. You cannot log in again."
                    else:
                        # success: set session and redirect to vote or admin dashboard
                        session.clear()
                        session["user_id"] = user["id"]
                        session["identifier"] = user["identifier"]
                        session["role"] = user["role"]
                        return redirect("/vote" if role != "admin" else "/results")
        finally:
            cur.close(); conn.close()
    return render_template_string(login_tpl, msg=msg)

@app.route("/vote", methods=["GET","POST"])
def vote():
    if "user_id" not in session or session.get("role") not in ("student","teacher"):
        return redirect("/")
    role = session.get("role")
    user_id = session.get("user_id")

    conn = get_db()
    cur = conn.cursor(dictionary=True)
    try:
        if request.method == "POST":
            # compute weight
            weight = 5 if role == "teacher" else 1

            # iterate over posted fields (each key is post name; value is candidate id)
            # Ensure we only accept candidate ids that exist
            selections = []
            for key, val in request.form.items():
                try:
                    cand_id = int(val)
                except:
                    continue
                selections.append(cand_id)

            if not selections:
                return "No selection made. Go back and choose candidates."

            # Insert votes rows
            for cid in selections:
                cur.execute("INSERT INTO votes (user_id, candidate_id, weight) VALUES (%s, %s, %s)", (user_id, cid, weight))
            # mark user as voted
            cur.execute("UPDATE users SET has_voted = TRUE WHERE id = %s", (user_id,))
            conn.commit()
            session.clear()
            return "<h3 style='font-family:Arial;color:#c6ffd5'>Vote submitted — thank you! <a href='/'>Return to login</a></h3>"
        else:
            # show ballot grouped by post
            cur.execute("SELECT id, name, post FROM candidates ORDER BY post, id")
            rows = cur.fetchall()
            grouped = defaultdict(list)
            for r in rows:
                grouped[r["post"]].append(r)
            # convert to normal dict for templating
            return render_template_string(vote_tpl, grouped=dict(grouped), role=role)
    finally:
        cur.close(); conn.close()

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

# Admin login separate (optional)
@app.route("/admin-login", methods=["GET","POST"])
def admin_login():
    msg = None
    if request.method == "POST":
        username = request.form.get("username","").strip()
        password = request.form.get("password","").strip()
        conn = get_db(); cur = conn.cursor(dictionary=True)
        try:
            cur.execute("SELECT * FROM users WHERE identifier=%s AND role='admin'", (username,))
            admin = cur.fetchone()
            if not admin or admin.get("password") != password:
                msg = "Invalid admin credentials."
            else:
                session.clear(); session["user_id"] = admin["id"]; session["role"] = "admin"
                return redirect("/results")
        finally:
            cur.close(); conn.close()
    return render_template_string(admin_login_tpl, msg=msg)

@app.route("/results")
def results():
    if session.get("role") != "admin":
        return redirect("/admin-login")
    return render_template_string(results_tpl)

@app.route("/api/results")
def api_results():
    conn = get_db(); cur = conn.cursor(dictionary=True)
    try:
        # Aggregate weighted votes per candidate and group by post
        cur.execute("""
            SELECT c.post, c.name, COALESCE(SUM(v.weight),0) AS votes
            FROM candidates c
            LEFT JOIN votes v ON v.candidate_id = c.id
            GROUP BY c.post, c.id
            ORDER BY c.post, votes DESC;
        """)
        rows = cur.fetchall()
        out = defaultdict(list)
        for r in rows:
            out[r["post"]].append({"name": r["name"], "votes": int(r["votes"])})
        return jsonify(out)
    finally:
        cur.close(); conn.close()

# optional: admin reset (clears votes and has_voted). Protected by admin role.
@app.route("/admin/reset", methods=["POST"])
def admin_reset():
    if session.get("role") != "admin":
        return "Forbidden", 403
    conn = get_db(); cur = conn.cursor()
    try:
        cur.execute("DELETE FROM votes")
        cur.execute("UPDATE users SET has_voted = FALSE")
        conn.commit()
        return "Reset done"
    finally:
        cur.close(); conn.close()

# ----------------------------
# Run server
# ----------------------------
if __name__ == "__main__":
    app.run(host='0.0.0.0', port=5000)

