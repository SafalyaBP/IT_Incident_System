from flask import Flask, request, jsonify, send_from_directory
import sqlite3, os, datetime

app = Flask(__name__, static_folder='../frontend', static_url_path='')
os.makedirs('database', exist_ok=True)

def get_db():
    conn = sqlite3.connect('database/it_system.db')
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    # Users Table - Employee + Admin
    conn.execute('''CREATE TABLE IF NOT EXISTS users (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT, email TEXT UNIQUE, password TEXT, role TEXT DEFAULT 'employee')''')
    # Tickets Table - Full Features
    conn.execute('''CREATE TABLE IF NOT EXISTS tickets (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        title TEXT, category TEXT, priority TEXT,
        description TEXT, status TEXT DEFAULT 'Open',
        assigned_to TEXT DEFAULT 'Unassigned',
        team TEXT DEFAULT 'IT Support',
        deadline TEXT, created_by TEXT,
        created_at TEXT, escalated INTEGER DEFAULT 0)''')
    # Activity Logs
    conn.execute('''CREATE TABLE IF NOT EXISTS logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ticket_id INTEGER, action TEXT, by_user TEXT, time TEXT)''')
    # Default Admin
    try:
        conn.execute("INSERT INTO users (name,email,password,role) VALUES (?,?,?,?)",
                     ('Admin','admin@gmail.com','1234','admin'))
    except: pass
    conn.commit(); conn.close()

init_db()

def log_action(tid, action, user):
    conn = get_db()
    conn.execute("INSERT INTO logs (ticket_id,action,by_user,time) VALUES (?,?,?,?)",
                 (tid, action, user, str(datetime.datetime.now())[:19]))
    conn.commit(); conn.close()

@app.route('/')
def home():
    return send_from_directory('../frontend', 'index.html')

# --- AUTH ---
@app.route('/api/register', methods=['POST'])
def register():
    d = request.json
    conn = get_db()
    try:
        conn.execute("INSERT INTO users (name,email,password,role) VALUES (?,?,?,?)",
                     (d['name'], d['email'], d['password'], d.get('role','employee')))
        conn.commit(); return jsonify({'message':'Registered! Please Login'})
    except:
        return jsonify({'message':'Email already exists'}), 400
    finally: conn.close()

@app.route('/api/login', methods=['POST'])
def login():
    d = request.json
    conn = get_db()
    u = conn.execute("SELECT * FROM users WHERE email=? AND password=?",
                     (d['email'], d['password'])).fetchone()
    conn.close()
    if u: return jsonify(dict(u))
    return jsonify({'message':'Wrong Email / Password'}), 401

# --- TICKETS ---
@app.route('/api/tickets', methods=['GET'])
def get_tickets():
    search = request.args.get('search','')
    status = request.args.get('status','')
    priority = request.args.get('priority','')
    q = "SELECT * FROM tickets WHERE 1=1"
    params = []
    if search:
        q += " AND (title LIKE ? OR description LIKE ?)"
        params += [f'%{search}%', f'%{search}%']
    if status: q += " AND status=?"; params.append(status)
    if priority: q += " AND priority=?"; params.append(priority)
    q += " ORDER BY id DESC"
    conn = get_db()
    tickets = conn.execute(q, params).fetchall()
    conn.close()
    return jsonify([dict(t) for t in tickets])

@app.route('/api/tickets', methods=['POST'])
def create_ticket():
    d = request.json
    now = str(datetime.datetime.now())[:19]
    conn = get_db()
    cur = conn.execute('''INSERT INTO tickets 
        (title,category,priority,description,status,assigned_to,team,deadline,created_by,created_at)
        VALUES (?,?,?,?,?,?,?,?,?,?)''',
        (d['title'], d['category'], d['priority'], d['description'],
         'Open', d.get('assigned_to','Unassigned'), d.get('team','IT Support'),
         d.get('deadline',''), d.get('created_by','Employee'), now))
    tid = cur.lastrowid
    conn.commit(); conn.close()
    log_action(tid, 'Ticket Created', d.get('created_by','Employee'))
    return jsonify({'message':'Ticket Created'})

@app.route('/api/tickets/<int:tid>', methods=['PUT'])
def update_ticket(tid):
    d = request.json
    conn = get_db()
    # Escalation Check - High/Critical + Open > 1 day = Escalated
    esc = 1 if d.get('priority') in ['High','Critical'] and d.get('status')=='Open' else 0
    conn.execute('''UPDATE tickets SET status=?, priority=?, assigned_to=?, team=?, deadline=?, escalated=?
        WHERE id=?''', (d.get('status'), d.get('priority'), d.get('assigned_to'),
        d.get('team'), d.get('deadline'), esc, tid))
    conn.commit(); conn.close()
    log_action(tid, f"Updated to {d.get('status')}", d.get('by_user','Admin'))
    return jsonify({'message':'Updated'})

@app.route('/api/tickets/<int:tid>', methods=['DELETE'])
def delete_ticket(tid):
    conn = get_db()
    conn.execute("DELETE FROM tickets WHERE id=?", (tid,))
    conn.commit(); conn.close()
    return jsonify({'message':'Deleted'})

# --- DASHBOARD STATS + LOGS + REPORT ---
@app.route('/api/stats')
def stats():
    conn = get_db()
    total = conn.execute("SELECT COUNT(*) c FROM tickets").fetchone()['c']
    open_c = conn.execute("SELECT COUNT(*) c FROM tickets WHERE status='Open'").fetchone()['c']
    prog = conn.execute("SELECT COUNT(*) c FROM tickets WHERE status='In Progress'").fetchone()['c']
    resolved = conn.execute("SELECT COUNT(*) c FROM tickets WHERE status='Resolved'").fetchone()['c']
    closed = conn.execute("SELECT COUNT(*) c FROM tickets WHERE status='Closed'").fetchone()['c']
    esc_c = conn.execute("SELECT COUNT(*) c FROM tickets WHERE escalated=1").fetchone()['c']
    conn.close()
    return jsonify({'total':total,'open':open_c,'inprogress':prog,'resolved':resolved,'closed':closed,'escalated':esc_c})

@app.route('/api/logs/<int:tid>')
def get_logs(tid):
    conn = get_db()
    logs = conn.execute("SELECT * FROM logs WHERE ticket_id=? ORDER BY id DESC",(tid,)).fetchall()
    conn.close()
    return jsonify([dict(l) for l in logs])

if __name__ == '__main__':
    app.run(debug=True)