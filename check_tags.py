import asyncio, logging
from asyncua import Client, ua
from plc_tags import TAGS
 
URL = "opc.tcp://192.168.100.2:4840"
logging.getLogger("asyncua").setLevel(logging.CRITICAL)
 
 
async def main():
    async with Client(URL, timeout=5) as client:
        # ---------- 1) Read every tag once ----------
        for name, node_id in TAGS.items():
            try:
                value = await client.get_node(ua.NodeId.from_string(node_id)).read_value()
                print(f"{name:20} {value}")
            except ua.UaError as e:
                print(f"{name:20} ERROR {type(e).__name__}   {node_id}")
 
        # ---------- 2) Which data blocks does the PLC show? ----------
        try:
            blocks = client.get_node(ua.NodeId.from_string("ns=3;s=DataBlocksGlobal"))
            names = [(await n.read_browse_name()).Name for n in await blocks.get_children()]
            print("\nData blocks:", ", ".join(sorted(names)) or "not visible")
        except ua.UaError as e:
            print("\nData blocks: ERROR", type(e).__name__)
 
        # ---------- 3) What is inside DB_Hold? ----------
        try:
            hold = client.get_node(ua.NodeId.from_string('ns=3;s="DB_Hold"'))
            names = [(await n.read_browse_name()).Name for n in await hold.get_children()]
            print("DB_Hold:", ", ".join(names) or "not visible")
        except ua.UaError as e:
            print("DB_Hold: ERROR", type(e).__name__)
 
 
asyncio.run(main())
 