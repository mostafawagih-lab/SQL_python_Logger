from plc_tags import COUNTERS
from sql_log import log_production

last = {}       # counter name -> last value


# ---------- Called on every counter change ----------
def on_counter(name, value, ts):
    old = last.get(name)
    last[name] = value
    if old is None:             # first value: only the start point
        return
    if value >= old:
        qty = value - old       # new pieces
    else:
        qty = value             # counter was reset in the PLC
    if qty > 0:
        machine_id, part_type = COUNTERS[name]
        log_production(ts, machine_id, part_type, qty)
        print(f"{ts:%H:%M:%S}  {name:10} +{qty}")