"""Local SQLite storage. Provider quotes remain in memory."""
import csv
import io
import json
import sqlite3
from datetime import date
from pathlib import Path

SAMPLE = [
    ("AAPL", "Apple", "Information Technology"), ("MSFT", "Microsoft", "Information Technology"),
    ("NVDA", "NVIDIA", "Information Technology"), ("AMZN", "Amazon", "Consumer Discretionary"),
    ("GOOGL", "Alphabet", "Communication Services"), ("META", "Meta Platforms", "Communication Services"),
    ("JPM", "JPMorgan Chase", "Financials"), ("V", "Visa", "Financials"),
    ("JNJ", "Johnson & Johnson", "Health Care"), ("XOM", "Exxon Mobil", "Energy"),
    ("WMT", "Walmart", "Consumer Staples"), ("CAT", "Caterpillar", "Industrials"),
]
import re
import math


def symbol(value):
    value = value.strip().upper()
    if not re.fullmatch(r"[A-Z][A-Z0-9.\-]{0,11}", value):
        raise ValueError("Invalid ticker symbol")
    return value


class Store:
    def __init__(self, path):
        self.path = str(path)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            db.executescript("""
            CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS universe(symbol TEXT PRIMARY KEY, name TEXT, sector TEXT, source TEXT, as_of TEXT);
            CREATE TABLE IF NOT EXISTS bars(symbol TEXT, day TEXT, close REAL, volume REAL, source TEXT, adjustment TEXT, open REAL, high REAL, low REAL, PRIMARY KEY(symbol,day));
            CREATE TABLE IF NOT EXISTS facts(symbol TEXT PRIMARY KEY, payload TEXT, retrieved TEXT);
            CREATE TABLE IF NOT EXISTS transactions(id INTEGER PRIMARY KEY AUTOINCREMENT, day TEXT, kind TEXT, symbol TEXT, quantity REAL, price REAL, amount REAL, fee REAL);
            CREATE TABLE IF NOT EXISTS alerts(id INTEGER PRIMARY KEY AUTOINCREMENT, symbol TEXT, direction TEXT, threshold REAL, active INTEGER DEFAULT 1, triggered INTEGER DEFAULT 0, triggered_at TEXT);
            """)
            existing={r[1] for r in db.execute("PRAGMA table_info(bars)")}
            for column in ("open","high","low"):
                if column not in existing:
                    db.execute(f"ALTER TABLE bars ADD COLUMN {column} REAL")
            if not db.execute("SELECT 1 FROM universe LIMIT 1").fetchone():
                db.executemany("INSERT INTO universe VALUES(?,?,?,?,?)",
                    [(s,n,c,"Illustrative sample universe",None) for s,n,c in SAMPLE])

    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        return db

    def rows(self, sql, args=()):
        with self.connect() as db:
            return [dict(row) for row in db.execute(sql,args).fetchall()]

    def setting(self, key, default=None):
        rows = self.rows("SELECT value FROM settings WHERE key=?", (key,))
        return json.loads(rows[0]["value"]) if rows else default

    def set_setting(self, key, value):
        with self.connect() as db:
            db.execute("INSERT OR REPLACE INTO settings VALUES(?,?)",(key,json.dumps(value)))

    def universe(self, query=""):
        rows = self.rows("SELECT * FROM universe ORDER BY symbol")
        q = query.strip().lower()
        return [r for r in rows if q in (r["symbol"]+" "+r["name"]+" "+r["sector"]).lower()]

    def import_universe(self, content, source, as_of):
        date.fromisoformat(as_of)
        if not source.strip() or len(source)>200:
            raise ValueError("A source of at most 200 characters is required")
        reader = csv.DictReader(io.StringIO(content))
        if not {"symbol","name","sector"}.issubset(reader.fieldnames or []):
            raise ValueError("CSV requires symbol,name,sector columns")
        items, seen = [], set()
        for row in reader:
            s = symbol(row["symbol"])
            if s in seen or not row["name"].strip() or not row["sector"].strip():
                raise ValueError("Duplicate symbol or missing name/sector")
            seen.add(s)
            items.append((s,row["name"].strip()[:150],row["sector"].strip()[:100],source,as_of))
        if not 1 <= len(items) <= 2000:
            raise ValueError("Import between 1 and 2000 rows")
        with self.connect() as db:
            db.execute("DELETE FROM universe")
            db.executemany("INSERT INTO universe VALUES(?,?,?,?,?)", items)
        return len(items)

    def import_bars(self, ticker, content, adjustment, source):
        ticker = symbol(ticker)
        if adjustment not in ("raw","split-adjusted","total-return"):
            raise ValueError("Select raw, split-adjusted or total-return prices")
        if not source.strip():
            raise ValueError("Source is required")
        reader = csv.DictReader(io.StringIO(content))
        if not {"date","close"}.issubset(reader.fieldnames or []):
            raise ValueError("CSV requires date,close and optional volume")
        items, seen = [], set()
        for row in reader:
            day = date.fromisoformat(row["date"]).isoformat()
            close = float(row["close"])
            volume = float(row["volume"]) if row.get("volume") else None
            if day in seen or not math.isfinite(close) or close <= 0 or (volume is not None and (not math.isfinite(volume) or volume < 0)):
                raise ValueError("Duplicate date or invalid price/volume")
            seen.add(day)
            ohl=[float(row[k]) if row.get(k) else None for k in ("open","high","low")]
            if any(v is not None and (not math.isfinite(v) or v<=0) for v in ohl):
                raise ValueError("Invalid OHLC values")
            if any(v is not None for v in ohl):
                op,hi,lo=ohl
                if None in ohl or hi<max(op,close) or lo>min(op,close):
                    raise ValueError("OHLC values must be complete and consistent")
            items.append((ticker,day,close,volume,source[:200],adjustment,*ohl))
        if not 1 <= len(items) <= 50000:
            raise ValueError("Import between 1 and 50000 rows")
        with self.connect() as db:
            db.execute("DELETE FROM bars WHERE symbol=?",(ticker,))
            db.executemany("INSERT INTO bars(symbol,day,close,volume,source,adjustment,open,high,low) VALUES(?,?,?,?,?,?,?,?,?)", items)
        return len(items)

    def bars(self, ticker):
        return self.rows("SELECT * FROM bars WHERE symbol=? ORDER BY day",(symbol(ticker),))

    def facts(self, ticker):
        rows = self.rows("SELECT payload FROM facts WHERE symbol=?",(symbol(ticker),))
        return json.loads(rows[0]["payload"]) if rows else None

    def save_facts(self, ticker, payload, retrieved):
        with self.connect() as db:
            db.execute("INSERT OR REPLACE INTO facts VALUES(?,?,?)",(symbol(ticker),json.dumps(payload),retrieved))

    def transactions(self):
        return self.rows("SELECT * FROM transactions ORDER BY day,id")

    def add_transaction(self, item, validate):
        with self.connect() as db:
            cur=db.execute("INSERT INTO transactions(day,kind,symbol,quantity,price,amount,fee) VALUES(?,?,?,?,?,?,?)",
                tuple(item[k] for k in ("day","kind","symbol","quantity","price","amount","fee")))
            rows=[dict(r) for r in db.execute("SELECT * FROM transactions ORDER BY day,id")]
            validate(rows)
            return cur.lastrowid

    def delete_transaction(self, tid, validate):
        with self.connect() as db:
            db.execute("DELETE FROM transactions WHERE id=?",(tid,))
            validate([dict(r) for r in db.execute("SELECT * FROM transactions ORDER BY day,id")])
