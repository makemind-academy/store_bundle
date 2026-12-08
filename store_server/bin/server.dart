import 'dart:convert';
import 'dart:io';

import 'package:mcp_server/mcp_server.dart';

import 'serve_bundle.dart';

/// store_server — the unmanned store's own facts.
///
/// The bundle next door has no code in it. It declares a screen and says which
/// tool a button calls. This is where those tools live, and the split is the
/// point of the article: the person who edits the screen and the person who
/// owns the stock are not the same person and should not be editing the same
/// file.
void main(List<String> args) async {
  // Relative paths below are the server folder's, wherever the server is started from.
  Directory.current = File.fromUri(Platform.script).parent.parent;
  const config = McpServerConfig(
    name: 'Unmanned Store',
    version: '1.0.1',
    capabilities: ServerCapabilities(
      tools: ToolsCapability(listChanged: true),
      resources: ResourcesCapability(listChanged: true),
    ),
  );

  final server = McpServer.createServer(config);
  StoreServer(server).register();
  // The screen next door. AppPlayer reads it from here and sends the pages'
  // tool calls back to the tools above.
  registerBundleUi(server, '../unmanned_store.mbd');

  final transport = McpServer.createStdioTransport().get();
  server.connect(transport);

  // A stdio server lives as long as its client: when the client closes
  // the connection, the process ends with it.
  await transport.onClose;
  exit(0);
}

/// "1 slot", "2 slots". A screen that says "1 slot(s)" is a screen nobody
/// proofread.
String _plural(int n, String one) => "$n $one" + (n == 1 ? "" : "s");

class StoreServer {
  StoreServer(this.server);

  final Server server;

  static const _storeName = 'Ice cream — Elm Street branch';

  /// Stock as a vending route would hold it: what is on hand, and the level at
  /// which someone has to drive over.
  final _stock = <Map<String, dynamic>>[
    {'name': 'Cone vanilla', 'onHand': 3, 'reorderAt': 8, 'price': 250},
    {'name': 'Cone choco', 'onHand': 11, 'reorderAt': 8, 'price': 250},
    {'name': 'Bar mint', 'onHand': 2, 'reorderAt': 6, 'price': 200},
    {'name': 'Tub 474ml', 'onHand': 9, 'reorderAt': 4, 'price': 980},
    {'name': 'Soda can', 'onHand': 1, 'reorderAt': 12, 'price': 150},
  ];

  int _salesToday = 21430;
  String _notice = '';

  List<Map<String, dynamic>> get _low =>
      _stock.where((i) => (i['onHand'] as int) <= (i['reorderAt'] as int)).toList();

  void register() {
    server.addTool(
      name: 'store.today',
      description: "Today's takings and the stock as it stands",
      inputSchema: const {'type': 'object', 'properties': {}},
      handler: (args) async => _state(),
    );

    server.addTool(
      name: 'store.reorder',
      description: 'Order everything that is below its reorder point',
      inputSchema: const {'type': 'object', 'properties': {}},
      handler: (args) async {
        final low = _low;
        if (low.isEmpty) {
          _notice = 'Nothing to order';
          return _state();
        }
        // Top each low item back up to twice its reorder point — the amount a
        // driver would actually load, not "one more".
        var lines = 0;
        for (final item in low) {
          final target = (item['reorderAt'] as int) * 2;
          item['onHand'] = target;
          lines++;
        }
        _notice = 'Ordered ${_plural(lines, "line")} — next visit will top them up';
        return _state();
      },
    );
  }

  /// Money as the store prints it, once, here. Amounts are cents.
  static String _usd(int cents) {
    final dollars = (cents ~/ 100).toString();
    final buf = StringBuffer();
    for (var i = 0; i < dollars.length; i++) {
      if (i > 0 && (dollars.length - i) % 3 == 0) buf.write(',');
      buf.write(dollars[i]);
    }
    return '\$$buf.${(cents % 100).toString().padLeft(2, '0')}';
  }

  CallToolResult _state() {
    final low = _low;
    return CallToolResult(
      content: [
        TextContent(
          text: jsonEncode({
            'storeName': _storeName,
            'salesToday': _salesToday,
            'salesLabel': _usd(_salesToday),
            'lowCount': low.length,
            // Labels, not raw numbers: the shelf screen and the restock list
            // print the same figures, and a screen that formats its own would
            // eventually format them differently.
            'items': _stock
                .map((i) => {
                      ...i,
                      'priceLabel': _usd(i['price'] as int),
                      'onHandLabel': '${i['onHand']}',
                      'status': (i['onHand'] as int) <= (i['reorderAt'] as int)
                          ? 'low'
                          : '',
                      'statusLabel': (i['onHand'] as int) <= (i['reorderAt'] as int)
                          ? 'LOW'
                          : '',
                    })
                .toList(),
            'low': low
                .map((i) => {
                      ...i,
                      'suggest': (i['reorderAt'] as int) * 2 - (i['onHand'] as int),
                      'onHandLabel': '${i['onHand']}',
                      'reorderAtLabel': '${i['reorderAt']}',
                      'suggestLabel':
                          '${(i['reorderAt'] as int) * 2 - (i['onHand'] as int)}',
                    })
                .toList(),
            // The rule that makes an unmanned shelf work: the van comes when
            // it comes, so a line is ordered before it runs out, not after.
            'visitRule': 'Restocked on the next van visit · order before empty',
            'notice': _notice,
          }),
        ),
      ],
    );
  }
}
