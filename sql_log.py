import queue, threading, time
from db import connect_mysql, connect_mssql

RETRY_S = 5                 # seconds between connection attempts


# ---------- One writer (thread + queue) per database ----------
class Writer:
    def __init__(self, name, connect, mark):
        self.name = name
        self.connect = connect
        self.mark = mark            # value mark: MySQL %s, MS SQL ?
        self.conn = None
        self.jobs = queue.Queue()   # commands waiting to be written
        threading.Thread(target=self.run, daemon=True).start()

    # ---------- Runs all the time in its own thread ----------
    def run(self):
        while True:
            sql, values = self.jobs.get()       # wait for a command
            while not self.write(sql, values):  # link lost -> try again
                time.sleep(RETRY_S)
            self.jobs.task_done()

    # ---------- True = finished, False = try again later ----------
    def write(self, sql, values):
        try:
            if self.conn is None:
                self.conn = self.connect()
                print(f"{self.name} connected")
            self.conn.cursor().execute(sql.replace("?", self.mark), values)
            self.conn.commit()
            return True
        except Exception as e:
            print(f"{self.name} ERROR: {e}")
            if self.link_ok():
                return True                     # link is good, row is wrong -> skip it
            self.conn = None
            return False

    # ---------- Is the connection still working? ----------
    def link_ok(self):
        try:
            self.conn.rollback()
            cur = self.conn.cursor()
            cur.execute("SELECT 1")
            cur.fetchall()
            return True
        except Exception:
            return False


WRITERS = [
    Writer("MySQL", connect_mysql, "%s"),
    Writer("MS SQL", connect_mssql, "?"),
]


# ---------- Send one command to both databases ----------
def send(sql, *values):
    for w in WRITERS:
        w.jobs.put((sql, values))


# ---------- Wait until everything is written (max. 10 s) ----------
def finish(max_s=10):
    end = time.monotonic() + max_s
    while any(w.jobs.unfinished_tasks for w in WRITERS) and time.monotonic() < end:
        time.sleep(0.1)


# ---------- Production: one row per piece ----------
def log_production(ts, machine_id, part_type, qty):
    send("INSERT INTO production (ts, machine_id, part_type, qty) VALUES (?, ?, ?, ?)",
         ts, machine_id, part_type, qty)

    # ---------- Error appeared: new row, only if no error is open ----------
def open_error(ts, machine_id, part_type):
    send("INSERT INTO machine_errors (machine_id, part_type, occurred_at) "
         "SELECT id, ?, ? FROM machines WHERE id = ? AND NOT EXISTS "
         "(SELECT 1 FROM machine_errors WHERE machine_id = ? AND cleared_at IS NULL)",
         part_type, ts, machine_id, machine_id)


# ---------- Error gone: complete the open row ----------
def close_error(ts, machine_id):
    send("UPDATE machine_errors SET cleared_at = ? WHERE machine_id = ? AND cleared_at IS NULL",
         ts, machine_id)


# ---------- Downtime: reason "" = the machine is not stopped ----------
def set_downtime(ts, machine_id, reason):
    # 1) end the open stop if its reason is different
    send("UPDATE downtime SET ended_at = ? "
         "WHERE machine_id = ? AND ended_at IS NULL AND reason <> ?",
         ts, machine_id, reason)
    # 2) start a new stop, only if no stop is open
    if reason:
        send("INSERT INTO downtime (machine_id, reason, error_id, started_at) "
             "SELECT id, ?, "
             "(SELECT MAX(id) FROM machine_errors WHERE machine_id = ? AND cleared_at IS NULL), ? "
             "FROM machines WHERE id = ? AND NOT EXISTS "
             "(SELECT 1 FROM downtime WHERE machine_id = ? AND ended_at IS NULL)",
             reason, machine_id, ts, machine_id, machine_id)