"""SQLite-backed memory store — the system's persistent memory.
Pure stdlib. One file, JSON payload columns for flexibility.
"""
import sqlite3, json, os, time
from typing import List, Optional, Dict, Any
from .models import (JobPosting, MatchResult, Application, Contact,
                     InterviewQuestion, ActionItem)

SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs(
  id TEXT PRIMARY KEY, source TEXT, title TEXT, company TEXT, location TEXT,
  salary_text TEXT, url TEXT, description TEXT,
  salary_min_usd INTEGER, salary_max_usd INTEGER, fetched_at REAL, raw TEXT);
CREATE TABLE IF NOT EXISTS matches(
  job_id TEXT PRIMARY KEY, score REAL, recommended_variant TEXT,
  reasons TEXT, gaps TEXT, created_at REAL);
CREATE TABLE IF NOT EXISTS applications(
  id TEXT PRIMARY KEY, job_id TEXT, channel TEXT, status TEXT,
  resume_variant TEXT, notes TEXT, created_at REAL, updated_at REAL);
CREATE TABLE IF NOT EXISTS contacts(
  id TEXT PRIMARY KEY, name TEXT, channel TEXT, company TEXT, handle TEXT,
  notes TEXT, last_contact REAL);
CREATE TABLE IF NOT EXISTS questions(
  id TEXT PRIMARY KEY, topic TEXT, question TEXT, answer TEXT, company TEXT,
  difficulty TEXT, tags TEXT, source TEXT);
CREATE TABLE IF NOT EXISTS actions(
  id TEXT PRIMARY KEY, kind TEXT, channel TEXT, job_id TEXT, payload TEXT,
  status TEXT, created_at REAL);
CREATE TABLE IF NOT EXISTS events(
  id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, kind TEXT, data TEXT);
CREATE TABLE IF NOT EXISTS kv(k TEXT PRIMARY KEY, v TEXT);
"""

class Store:
    def __init__(self, path="data/career.db"):
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        self.path = path
        self.con = sqlite3.connect(path)
        self.con.row_factory = sqlite3.Row
        self.con.executescript(SCHEMA)
        self.con.commit()

    # ---- jobs
    def upsert_job(self, j: JobPosting):
        self.con.execute(
            """INSERT INTO jobs VALUES(:id,:source,:title,:company,:location,
               :salary_text,:url,:description,:salary_min_usd,:salary_max_usd,:fetched_at,:raw)
               ON CONFLICT(id) DO UPDATE SET title=excluded.title,company=excluded.company,
               location=excluded.location,salary_text=excluded.salary_text,url=excluded.url,
               description=excluded.description,salary_min_usd=excluded.salary_min_usd,
               salary_max_usd=excluded.salary_max_usd,fetched_at=excluded.fetched_at""",
            {**j.dict(), "raw": json.dumps(j.raw, ensure_ascii=False)})
        self.con.commit()

    def get_job(self, jid) -> Optional[JobPosting]:
        r = self.con.execute("SELECT * FROM jobs WHERE id=?", (jid,)).fetchone()
        return self._job(r) if r else None

    def list_jobs(self, limit=200) -> List[JobPosting]:
        rs = self.con.execute("SELECT * FROM jobs ORDER BY fetched_at DESC LIMIT ?", (limit,)).fetchall()
        return [self._job(r) for r in rs]

    @staticmethod
    def _job(r):
        d = dict(r); d["raw"] = json.loads(d.get("raw") or "{}")
        return JobPosting(**d)

    # ---- matches
    def add_match(self, m: MatchResult):
        self.con.execute(
            "INSERT OR REPLACE INTO matches VALUES(?,?,?,?,?,?)",
            (m.job_id, m.score, m.recommended_variant,
             json.dumps(m.reasons, ensure_ascii=False),
             json.dumps(m.gaps, ensure_ascii=False), time.time()))
        self.con.commit()

    def get_match(self, jid) -> Optional[MatchResult]:
        r = self.con.execute("SELECT * FROM matches WHERE job_id=?", (jid,)).fetchone()
        if not r: return None
        return MatchResult(r["job_id"], r["score"], r["recommended_variant"],
                           json.loads(r["reasons"]), json.loads(r["gaps"]))

    def top_matches(self, limit=20):
        rs = self.con.execute(
            """SELECT m.*, j.title, j.company, j.location, j.salary_text, j.url
               FROM matches m JOIN jobs j ON j.id=m.job_id
               ORDER BY m.score DESC LIMIT ?""", (limit,)).fetchall()
        return [dict(r) for r in rs]

    # ---- applications
    def upsert_application(self, a: Application):
        a.updated_at = time.time()
        self.con.execute("INSERT OR REPLACE INTO applications VALUES(?,?,?,?,?,?,?,?)",
            (a.id, a.job_id, a.channel, a.status, a.resume_variant, a.notes,
             a.created_at, a.updated_at))
        self.con.commit()

    def list_applications(self):
        rs = self.con.execute("SELECT * FROM applications ORDER BY updated_at DESC").fetchall()
        return [Application(**dict(r)) for r in rs]

    # ---- contacts
    def add_contact(self, c: Contact):
        self.con.execute("INSERT OR REPLACE INTO contacts VALUES(?,?,?,?,?,?,?)",
            (c.id, c.name, c.channel, c.company, c.handle, c.notes, c.last_contact))
        self.con.commit()

    def list_contacts(self):
        rs = self.con.execute("SELECT * FROM contacts ORDER BY last_contact DESC").fetchall()
        return [Contact(**dict(r)) for r in rs]

    # ---- questions / interview bank
    def add_question(self, q: InterviewQuestion):
        self.con.execute("INSERT OR REPLACE INTO questions VALUES(?,?,?,?,?,?,?,?)",
            (q.id, q.topic, q.question, q.answer, q.company, q.difficulty,
             json.dumps(q.tags, ensure_ascii=False), q.source))
        self.con.commit()

    def search_questions(self, query="", topic=None, company=None, limit=20):
        sql = "SELECT * FROM questions WHERE 1=1"; args = []
        if topic:   sql += " AND topic=?"; args.append(topic)
        if company: sql += " AND company=?"; args.append(company)
        if query:   sql += " AND (question LIKE ? OR answer LIKE ?)"; args += [f"%{query}%", f"%{query}%"]
        sql += " LIMIT ?"; args.append(limit)
        rs = self.con.execute(sql, args).fetchall()
        out = []
        for r in rs:
            d = dict(r); d["tags"] = json.loads(d.get("tags") or "[]")
            out.append(InterviewQuestion(**d))
        return out

    def count_questions(self):
        return self.con.execute("SELECT COUNT(*) c FROM questions").fetchone()["c"]

    # ---- action queue (the hybrid gate)
    def enqueue_action(self, a: ActionItem):
        self.con.execute("INSERT OR REPLACE INTO actions VALUES(?,?,?,?,?,?,?)",
            (a.id, a.kind, a.channel, a.job_id, json.dumps(a.payload, ensure_ascii=False),
             a.status, a.created_at))
        self.con.commit()

    def list_actions(self, status=None):
        if status:
            rs = self.con.execute("SELECT * FROM actions WHERE status=? ORDER BY created_at", (status,)).fetchall()
        else:
            rs = self.con.execute("SELECT * FROM actions ORDER BY created_at").fetchall()
        out = []
        for r in rs:
            d = dict(r); d["payload"] = json.loads(d.get("payload") or "{}")
            out.append(ActionItem(**d))
        return out

    def update_action(self, action_id, status):
        self.con.execute("UPDATE actions SET status=? WHERE id=?", (status, action_id))
        self.con.commit()

    def get_action(self, action_id):
        r = self.con.execute("SELECT * FROM actions WHERE id=?", (action_id,)).fetchone()
        if not r: return None
        d = dict(r); d["payload"] = json.loads(d.get("payload") or "{}")
        return ActionItem(**d)

    # ---- events + kv
    def log_event(self, kind, data: Dict[str, Any]):
        self.con.execute("INSERT INTO events(ts,kind,data) VALUES(?,?,?)",
                         (time.time(), kind, json.dumps(data, ensure_ascii=False)))
        self.con.commit()

    def recent_events(self, limit=50):
        rs = self.con.execute("SELECT * FROM events ORDER BY ts DESC LIMIT ?", (limit,)).fetchall()
        return [{"ts": r["ts"], "kind": r["kind"], "data": json.loads(r["data"])} for r in rs]

    def set_kv(self, k, v): 
        self.con.execute("INSERT OR REPLACE INTO kv VALUES(?,?)", (k, json.dumps(v, ensure_ascii=False))); self.con.commit()
    def get_kv(self, k, default=None):
        r = self.con.execute("SELECT v FROM kv WHERE k=?", (k,)).fetchone()
        return json.loads(r["v"]) if r else default

    def stats(self):
        c = self.con.execute
        return {
            "jobs": c("SELECT COUNT(*) n FROM jobs").fetchone()["n"],
            "matches": c("SELECT COUNT(*) n FROM matches").fetchone()["n"],
            "applications": c("SELECT COUNT(*) n FROM applications").fetchone()["n"],
            "contacts": c("SELECT COUNT(*) n FROM contacts").fetchone()["n"],
            "questions": c("SELECT COUNT(*) n FROM questions").fetchone()["n"],
            "pending_actions": c("SELECT COUNT(*) n FROM actions WHERE status='pending'").fetchone()["n"],
        }
