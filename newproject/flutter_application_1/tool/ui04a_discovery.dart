// Development-only entry point. No production routes, accounts or storage.
import 'package:fansivibe/app/router/router_shell.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

import 'discovery_prototype/browse.dart';
import 'discovery_prototype/catalogue.dart';
import 'discovery_prototype/detail.dart';
import 'discovery_prototype/session.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  final query = Uri.base.queryParameters;
  final session = DiscoverySession();
  session.selectCategory(
    Category.values
        .where((value) => value.name == query['category'])
        .firstOrNull,
  );
  if (query['mode'] == 'for-you') session.selectMode(DiscoveryMode.forYou);
  if (query['sample'] == 'limited') session.setSample(false);
  session.search(query['search'] ?? '');
  final state =
      DemoState.values
          .where((value) => value.name == query['state'])
          .firstOrNull ??
      DemoState.ready;
  final example = entriesById[query['entry']];
  final path = example != null
      ? '/discover/reference/${example.id}'
      : query['view'] == 'saved'
      ? '/discover/saved'
      : '/discover';
  // Legacy Discovery tools retain their existing widgets. The local
  // client never sends requests or supplies commercial results.
  http.runWithClient(
    () => runApp(
      DiscoveryPrototype(session: session, state: state, initialPath: path),
    ),
    () => MockClient((_) async => http.Response('{"items":[]}', 200)),
  );
}

class DiscoveryPrototype extends StatefulWidget {
  const DiscoveryPrototype({
    super.key,
    required this.session,
    this.state = DemoState.ready,
    this.initialPath = '/discover',
  });
  final DiscoverySession session;
  final DemoState state;
  final String initialPath;

  @override
  State<DiscoveryPrototype> createState() => _DiscoveryPrototypeState();
}

class _DiscoveryPrototypeState extends State<DiscoveryPrototype> {
  late final GoRouter _router = GoRouter(
    initialLocation: widget.initialPath,
    overridePlatformDefaultLocation: true,
    routes: [
      StatefulShellRoute.indexedStack(
        builder: (_, _, shell) => RouterShell(navigationShell: shell),
        branches: [
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: '/home',
                builder: (context, _) => _CompanionTab(
                  title: 'Home',
                  body: 'Explore the Discovery 2.0 prototype.',
                  action: 'Open Discover',
                  onTap: () => context.go('/discover'),
                ),
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: '/discover',
                builder: (_, _) => DiscoveryBrowse(
                  session: widget.session,
                  initial: widget.state,
                ),
                routes: [
                  GoRoute(
                    path: 'saved',
                    builder: (_, _) =>
                        SavedInspiration(session: widget.session),
                  ),
                  GoRoute(
                    path: 'reference/:id',
                    builder: (context, state) {
                      final entry = entriesById[state.pathParameters['id']];
                      return entry == null
                          ? _CompanionTab(
                              title: 'Reference unavailable',
                              body:
                                  'This reference is missing from the sample catalogue.',
                              action: 'Back to Discover',
                              onTap: () => context.go('/discover'),
                            )
                          : EntryDetail(
                              session: widget.session,
                              entry: entry,
                              origin: 'Discovery',
                            );
                    },
                  ),
                ],
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: '/stylist',
                builder: (context, _) => _CompanionTab(
                  title: 'Stylist',
                  body:
                      'Open a reference in Discover for a preview that carries its selected style and occasion.',
                  action: 'Find a reference',
                  onTap: () => context.go('/discover'),
                ),
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: '/wardrobe',
                builder: (context, _) => Scaffold(
                  appBar: AppBar(title: const Text('Sample wardrobe')),
                  body: ListView(
                    padding: const EdgeInsets.all(20),
                    children: [
                      const Text('Avery’s demonstration wardrobe'),
                      for (final id in sampleProfile.owned)
                        ListTile(
                          title: Text(entriesById[id]!.name),
                          trailing: const Icon(Icons.chevron_right),
                          onTap: () => openEntry(
                            context,
                            widget.session,
                            entriesById[id]!,
                            origin: 'Sample wardrobe',
                          ),
                        ),
                    ],
                  ),
                ),
              ),
            ],
          ),
          StatefulShellBranch(
            routes: [
              GoRoute(
                path: '/profile',
                builder: (_, _) => SavedInspiration(session: widget.session),
              ),
            ],
          ),
        ],
      ),
    ],
  );

  @override
  void dispose() {
    _router.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => MaterialApp.router(
    debugShowCheckedModeBanner: false,
    title: 'Fansivibe · Discovery prototype',
    theme: FansivibeTheme.lightTheme,
    routerConfig: _router,
  );
}

class _CompanionTab extends StatelessWidget {
  const _CompanionTab({
    required this.title,
    required this.body,
    required this.action,
    required this.onTap,
  });
  final String title;
  final String body;
  final String action;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: Text(title)),
    body: ListView(
      padding: const EdgeInsets.all(20),
      children: [
        Text(body),
        const SizedBox(height: 12),
        Align(
          alignment: Alignment.centerLeft,
          child: FilledButton(onPressed: onTap, child: Text(action)),
        ),
      ],
    ),
  );
}
