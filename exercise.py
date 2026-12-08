#!/usr/bin/env python3
"""store-bundle exercise: change one fact on the server, leave the bundle alone.

Copies store_server and the bundle into a temporary folder, sets the soda can's
reorder point to 12 (as shipped), 1 and 0 in the copy's server.dart, and for
each one calls store.today and store.reorder. The sample's own files are not
touched, and the bundle is not touched in the copy either.

usage: python3 exercise.py      (needs dart on PATH)
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SHIPPED = "{'name': 'Soda can', 'onHand': 1, 'reorderAt': 12, 'price': 150}"


class Stdio:
    """The smallest MCP client: one JSON-RPC message per line over stdin/stdout."""

    def __init__(self, args):
        self.p = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, text=True)
        self.next_id = 1
        self.request("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                    "clientInfo": {"name": "exercise", "version": "1"}})
        self.send({"jsonrpc": "2.0", "method": "notifications/initialized"})

    def send(self, msg):
        self.p.stdin.write(json.dumps(msg) + "\n")
        self.p.stdin.flush()

    def request(self, method, params):
        rid = self.next_id
        self.next_id += 1
        self.send({"jsonrpc": "2.0", "id": rid, "method": method, "params": params})
        for line in self.p.stdout:
            msg = json.loads(line)
            if msg.get("id") == rid:
                if "error" in msg:
                    sys.exit(f"{method}: {msg['error']}")
                return msg["result"]
        sys.exit(f"{method}: the server closed before answering")

    def tool(self, name, args=None):
        result = self.request("tools/call", {"name": name, "arguments": args or {}})
        return json.loads(result["content"][0]["text"])

    def close(self):
        self.p.stdin.close()
        self.p.wait(timeout=10)


def main():
    with tempfile.TemporaryDirectory() as tmp:
        shutil.copytree(os.path.join(HERE, "store_server"), os.path.join(tmp, "store_server"),
                        ignore=shutil.ignore_patterns(".dart_tool", "build"))
        shutil.copytree(os.path.join(HERE, "unmanned_store.mbd"), os.path.join(tmp, "unmanned_store.mbd"))
        server = os.path.join(tmp, "store_server", "bin", "server.dart")
        source = open(server).read()
        if SHIPPED not in source:
            sys.exit("the soda can line in store_server/bin/server.dart is not the shipped one")
        subprocess.run(["dart", "pub", "get"], cwd=os.path.join(tmp, "store_server"),
                       stdout=subprocess.DEVNULL, check=True)
        print("rule: an item is LOW when on hand <= reorder point; soda can on hand = 1")
        for reorder_at in (12, 1, 0):
            with open(server, "w") as f:
                f.write(source.replace(SHIPPED, SHIPPED.replace("'reorderAt': 12", f"'reorderAt': {reorder_at}")))
            c = Stdio(["dart", "run", server])
            today = c.tool("store.today")
            soda = next(i for i in today["items"] if i["name"] == "Soda can")
            after = c.tool("store.reorder")
            c.close()
            print(f"soda can reorder at {reorder_at:2}: lowCount {today['lowCount']} | "
                  f"soda can {soda['statusLabel'] or '(ok)'} | store.reorder: {after['notice']}")


if __name__ == "__main__":
    main()
