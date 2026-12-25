import asyncio, logging
from datetime import datetime, timezone
from asyncua import Client, ua
from plc_tags import TAGS, COUNTERS, STATES
from downtime import on_state
from production import on_counter
from sql_log import finish

URL = "opc.tcp://192.168.100.2:4840"    # PLCSIM S7-1500 OPC UA server
PUBLISH_MS = 100                        # PLC sends changes every 100 ms
RETRY_S = 5                             # seconds between connection attempts

logging.getLogger("asyncua").setLevel(logging.CRITICAL)


# ---------- Receives the changes from the PLC ----------
class Handler:
    def __init__(self, names):
        self.names = names              # node -> counter name

    def datachange_notification(self, node, value, data):
        ts = data.monitored_item.Value.SourceTimestamp or datetime.now(timezone.utc)
        if ts.tzinfo is None:
            ts = ts.replace(tzinfo=timezone.utc)
        ts = ts.astimezone().replace(tzinfo=None)   # UTC -> local time
        name = self.names[node]
        if name in COUNTERS:
            on_counter(name, value, ts)
        else:
            on_state(name, value)


# ---------- One connection to the PLC ----------
async def run_once():
    async with Client(URL, timeout=5) as client:
        nodes = {client.get_node(ua.NodeId.from_string(node_id)): name
                 for name, node_id in TAGS.items()}
        sub = await client.create_subscription(PUBLISH_MS, Handler(nodes))
        results = await sub.subscribe_data_change(list(nodes))
        print(f"PLC connected, {len(nodes)} tags")
        for name, result in zip(nodes.values(), results):
            if isinstance(result, ua.StatusCode):   # the PLC refused this tag
                print(f"Tag not found: {name}")
                if name in STATES:
                    on_state(name, False)           # continue without it
        while True:                     # stay here until the link is lost
            await asyncio.sleep(1)
            await client.check_connection()


# ---------- Reconnect forever ----------
async def main():
    while True:
        try:
            await run_once()
        except Exception as e:
            print(f"PLC link lost ({type(e).__name__}), retry in {RETRY_S} s")
            await asyncio.sleep(RETRY_S)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:           # Ctrl + C
        finish()
        print("Stopped")