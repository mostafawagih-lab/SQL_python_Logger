# Machine numbers: same as the table "machines"
MACHINES = {"Metal": 1, "Blue": 2, "Green": 3}

# Counter name -> (machine_id, part_type)
COUNTERS = {}
for color, machine_id in MACHINES.items():
    COUNTERS[f"Lid_{color}"] = (machine_id, "LID")
    COUNTERS[f"Base_{color}"] = (machine_id, "BASE")

# Counter name -> NodeId in the PLC
TAGS = {name: f'ns=3;s="DB_Counters"."{name}"' for name in COUNTERS}

# State name -> NodeId in the PLC (on/off signals)
STATES = {
    "StoreFull": 'ns=3;s="DB_Hold"."StoreFull"',
    "RunRequest": 'ns=3;s="DB_Cmd"."RunRequest"',
}
for color in MACHINES:
    for signal in ["Has_Error", "Manual", "Is_Busy"]:
        STATES[f"{color}.{signal}"] = f'ns=3;s="DB_IO"."Sensors"."{color}_Machining_{signal}"'
    STATES[f"{color}.Produce_Lids"] = f'ns=3;s="DB_IO"."Actuators"."{color}_Machining_Produce_Lids"'

TAGS.update(STATES)         # read counters and states together

if __name__ == "__main__":
    for name, node_id in TAGS.items():
        print(name, node_id)