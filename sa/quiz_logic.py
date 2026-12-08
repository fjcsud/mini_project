import json, sqlite3, os
from pathlib import Path
from datetime import date, datetime, timedelta, timezone
DATA=json.loads(Path(__file__).with_name('quiz_data.json').read_text(encoding='utf-8'))
DB=Path(os.environ.get('QUIZ_DB_PATH', str(Path(__file__).with_name('quiz_history.db'))))
def today(): return datetime.now(timezone(timedelta(hours=9))).date()
def question(day): return DATA[(day-date(2026,12,7)).days % len(DATA)]
def connect():
    c=sqlite3.connect(DB, timeout=15)
    c.row_factory=sqlite3.Row
    c.execute('CREATE TABLE IF NOT EXISTS history (user TEXT, day TEXT, quiz_id INTEGER, answer TEXT, correct INTEGER, delta INTEGER, bonus INTEGER, streak INTEGER, recovered INTEGER DEFAULT 0, PRIMARY KEY(user,day))')
    c.execute("CREATE TABLE IF NOT EXISTS review (user TEXT, day TEXT, PRIMARY KEY(user,day))")
    c.execute("CREATE TABLE IF NOT EXISTS wallet_events (user TEXT, event_id TEXT, delta INTEGER, PRIMARY KEY(user,event_id))")
    c.commit()
    return c
def records(user):
    c=connect()
    try: return [dict(r) for r in c.execute('SELECT * FROM history WHERE user=? ORDER BY day DESC',(user,))]
    finally: c.close()
def balance(rows): return sum(r['delta']+r['bonus']+r['recovered'] for r in rows)
def streak(rows,day):
    dates={r['day'] for r in rows if r['correct']}; n=0
    while day.isoformat() in dates: n+=1; day-=timedelta(days=1)
    return n
def make_record(rows,day,answer):
    q=question(day); ok=answer==q['answer']; s=streak(rows,day-timedelta(days=1))+1 if ok else 0
    return dict(day=day.isoformat(),quiz_id=q['id'],answer=answer,correct=int(ok),delta=2 if ok else -1 if balance(rows)>0 else 0,bonus={3:1,7:3}.get(s,0),streak=s,recovered=0)
def submit(user,day,answer):
    if day!=today() or answer not in ('O','X'): return
    c=connect()
    try:
        with c:
            c.execute('BEGIN IMMEDIATE')
            rows=[dict(r) for r in c.execute('SELECT * FROM history WHERE user=?',(user,))]
            if any(r['day']==day.isoformat() for r in rows): return
            r=make_record(rows,day,answer)
            if not r['correct']: r['delta']=-1 if _wallet(c,user)>0 else 0
            c.execute('INSERT INTO history VALUES (?,?,?,?,?,?,?,?,?)',(user,*[r[k] for k in ('day','quiz_id','answer','correct','delta','bonus','streak','recovered')]))
    finally: c.close()
def can_recover(rows,r): return r['delta']==-1 and not r['recovered'] and not any(x['quiz_id']==r['quiz_id'] and x['recovered'] for x in rows)
def retry(user, day, answer):
    c=connect()
    try:
        with c:
            c.execute('BEGIN IMMEDIATE')
            rows=[dict(r) for r in c.execute('SELECT * FROM history WHERE user=?',(user,))]
            r=next((r for r in rows if r['day']==day),None)
            if not r or r['correct'] or answer!=BY_ID[r['quiz_id']]['answer']: return False
            if can_recover(rows,r):
                c.execute('UPDATE history SET recovered=1 WHERE user=? AND day=?',(user,day))
            c.execute('INSERT OR IGNORE INTO review VALUES (?,?)',(user,day))
            return True
    finally: c.close()

BY_ID={q['id']:q for q in DATA}

def reviewed(user):
    c=connect()
    try: return {r[0] for r in c.execute('SELECT day FROM review WHERE user=?',(user,))}
    finally: c.close()

def ranking():
    c=connect()
    try: return [dict(r) for r in c.execute('SELECT user, COUNT(*) AS attempts, SUM(correct) AS correct, SUM(delta+bonus+recovered) AS points FROM history GROUP BY user ORDER BY points DESC, correct DESC, user LIMIT 30')]
    finally: c.close()

def longest(rows): return max((streak(rows,date.fromisoformat(r['day'])) for r in rows),default=0)

# Optional shared wallet for the standalone SQLite prototype. Other modules must
# use this API and the same database to share the balance; existing history remains valid.
def wallet_balance(user):
    c=connect()
    try: return _wallet(c,user)
    finally: c.close()

def _wallet(c,user):
    a=c.execute('SELECT COALESCE(SUM(delta+bonus+recovered),0) FROM history WHERE user=?',(user,)).fetchone()[0]
    b=c.execute('SELECT COALESCE(SUM(delta),0) FROM wallet_events WHERE user=?',(user,)).fetchone()[0]
    return a+b

def wallet_event(user,event_id,delta):
    if not user or not event_id or type(delta) is not int: raise ValueError('Invalid wallet event')
    c=connect()
    try:
        with c:
            c.execute('BEGIN IMMEDIATE')
            old=c.execute('SELECT delta FROM wallet_events WHERE user=? AND event_id=?',(user,event_id)).fetchone()
            if old is not None: return old[0]==delta
            if _wallet(c,user)+delta<0: return False
            c.execute('INSERT INTO wallet_events VALUES (?,?,?)',(user,event_id,delta))
            return True
    finally: c.close()
