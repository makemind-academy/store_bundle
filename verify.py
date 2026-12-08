#!/usr/bin/env python3
"""store-bundle: a folder of JSON is the app; the store's facts come from the server.

Opens the store in AppPlayer, walks both routes, orders the low stock, edits one
line of JSON and reopens. No build anywhere.
"""
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "tools"))
from appplayer import AppPlayer  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
SERVER_ID = "com.makemind.sample.unmanned_store"
BUNDLE = os.path.join(HERE, "unmanned_store.mbd")
CAP = os.path.join(HERE, "captures")

ap = AppPlayer()
ap.register_server(SERVER_ID, "Unmanned Store", server_dir=os.path.join(HERE, "store_server"))
ap.restart()
ap.open_server(SERVER_ID)
ap.wait_text("LOW")  # store.today ran on init and its result merged into state
ap.expect_text("Ice cream")
ap.expect_text("$214.30")
ap.expect_aligned("$", min_rows=5)          # prices sit in one column whatever the name or badge
ap.shot(f"{CAP}/01_main.png")

ap.tap("What needs a visit")
ap.wait_text("bring")
ap.expect_aligned("bring", min_rows=3)
ap.shot(f"{CAP}/02_restock.png")

ap.tap("Order the lot")
ap.wait_text("Ordered 3 lines")
ap.expect_text("Nothing to bring")
ap.expect_no_text("bring 13")
ap.shot(f"{CAP}/03_restock_ordered.png")

# Edit the JSON and reopen: the wording turns the shelf into a laundrette and
# nothing is built. The store's name and its items come from the server, so
# they stay — that half-changed screen is the article's argument.
main = os.path.join(BUNDLE, "ui", "pages", "main.json")
backup = main + ".orig"
shutil.copy(main, backup)
try:
    before = open(main).read()
    after = (before
             .replace("Shelf · open 24 h", "Laundry · open 24 h")
             .replace("TAKINGS TODAY", "COIN BOX TODAY")
             .replace("{{lowCount}} lines at or below reorder", "{{lowCount}} machines need a look"))
    assert after != before
    open(main, "w").write(after)
    print(f"   edited ui/pages/main.json — {len(before.encode())} B -> {len(after.encode())} B, no compiler ran")
    ap.restart()
    ap.open_server(SERVER_ID)
    ap.wait_text("Laundry · open 24 h")
    ap.expect_text("machines need a look")
    ap.expect_text("Ice cream")                 # the name is the server's
    ap.expect_text("Cone vanilla")              # and so are the items
    ap.shot(f"{CAP}/04_edited_json.png")
finally:
    shutil.move(backup, main)
print("store-bundle: 2 routes walked, reorder cleared the list, json edit took effect with no build")
