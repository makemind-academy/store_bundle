# store-bundle

A folder of JSON is the app; the store's facts come from the server.

- Magazine: [A Folder of JSON Is the App](https://makemind.dev/en/build/a-folder-of-json-is-the-app)

## What is here

- `store_server/` — Dart MCP server (`mcp_server` from pub.dev). It holds the data and the tools and serves the app's pages as `ui://` resources.
- `unmanned_store.mbd/` — the app as a folder of JSON: `manifest.json` and the pages under `ui/`. Nothing in it is compiled.
- `captures/` — screenshots taken from AppPlayer by `verify.py`.
- `verify.py`, `verify.sh` — the check.
- `exercise.py` — the lesson's exercise: change the soda can's reorder point in a temporary copy of the server and call the tools again.

## Open it in AppPlayer

Find the full path of dart with `which dart`, then add a server app with that path as the command and `run <absolute path>/store_server/bin/server.dart` as the arguments. AppPlayer started from the Dock or Finder does not find `dart` by name alone. The server finds its own files from where it is, so no working folder is needed. The server serves its pages; the player draws them.

## Verify

```bash
bash verify.sh
```

Needs AppPlayer with the debug MCP on (see `tools/README.md`). The script checks that the bundle holds only JSON files, gets the server's packages and runs `dart analyze`. Then it opens the store in the player, checks the takings and the LOW lines, walks to the restock page and orders the low stock, edits three bits of text in `ui/pages/main.json` and reopens to see the new text with no build, and writes `captures/`.
