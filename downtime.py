import time
from datetime import datetime
from plc_tags import MACHINES, STATES
from sql_log import open_error, close_error, set_downtime

values = {}         # state name -> last value
errors = {}         # color -> last Has_Error
reasons = {}        # color -> last reason of the stop
jobs = {}           # color -> [part_type, time the job ended]


# ---------- Why is this machine stopped? ("" = not stopped) ----------
def find_reason(color):
    if values[f"{color}.Has_Error"]:
        return "ERROR"
    if values[f"{color}.Manual"]:
        return "MANUAL"
    if values[f"{color}.Is_Busy"]:
        return ""               # still finishing its job
    if values["StoreFull"]:
        return "STORE_FULL"
    if not values["RunRequest"]:
        return "PLANT_STOP"
    return ""


# ---------- Remember which part the machine is making ----------
def update_job(color, busy):
    if busy:
        jobs[color] = ["LID" if values[f"{color}.Produce_Lids"] else "BASE", None]
    elif color in jobs:
        jobs[color][1] = time.monotonic()


def current_part(color):
    part, ended = jobs.get(color, [None, None])
    # the error can arrive just after Is_Busy goes off -> wait 2 s before forgetting the job
    if ended is None or time.monotonic() - ended < 2:
        return part
    return None


# ---------- Called on every state change ----------
def on_state(name, value):
    old = values.get(name)
    values[name] = value
    if len(values) < len(STATES):       # wait for the first value of every tag
        return
    now = datetime.now()

    for color, machine_id in MACHINES.items():
        busy_tag = f"{color}.Is_Busy"
        if value != old and name == busy_tag or color not in reasons:
            update_job(color, values[busy_tag])

        error = values[f"{color}.Has_Error"]
        if errors.get(color) != error:
            errors[color] = error
            if error:
                open_error(now, machine_id, current_part(color))
            else:
                close_error(now, machine_id)

        reason = find_reason(color)
        if reasons.get(color) != reason:
            reasons[color] = reason
            set_downtime(now, machine_id, reason)
            print(f"{now:%H:%M:%S}  {color:6} {reason or 'OK'}")