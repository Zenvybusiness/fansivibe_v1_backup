import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/wardrobe/data/wardrobe_mock_data.dart';
import 'package:fansivibe/features/wardrobe/presentation/add_wardrobe_category_screen.dart';
import 'package:fansivibe/features/wardrobe/presentation/add_wardrobe_item_screen.dart';
import 'package:fansivibe/shared/theme/fansivibe_theme.dart';

Widget createTestApp() {
  return MaterialApp(
    theme: FansivibeTheme.darkTheme,
    home: const AddWardrobeCategoryScreen(),
  );
}

final GoRouter _addCategoryRouter = GoRouter(
  initialLocation: '/',
  routes: [
    GoRoute(
      path: '/',
      name: RouteNames.wardrobeAddCategory,
      builder: (_, __) => const AddWardrobeCategoryScreen(),
      routes: [
        GoRoute(
          path: 'add-item',
          name: RouteNames.wardrobeAddItem,
          builder: (_, state) {
            final category = state.extra as AddItemCategoryConfig?;
            return category != null
                ? AddWardrobeItemScreen(category: category)
                : const SizedBox();
          },
        ),
      ],
    ),
  ],
);

void main() {
  group('AddWardrobeCategoryScreen Widget Tests', () {
    testWidgets('renders title and subtitle', (WidgetTester tester) async {
      await tester.pumpWidget(createTestApp());

      expect(find.text('Add clothes'), findsOneWidget);
      expect(find.text('Add manually'), findsOneWidget);
    });

    testWidgets('renders all category cards with names and type counts', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(createTestApp());

      for (final category in AddItemConfig.categories) {
        expect(find.text(category.name), findsOneWidget);
      }
      // Verify type counts appear (some categories share the same count)
      expect(find.text('Clothing type'), findsOneWidget);
      final dropdown = find.byType(DropdownButtonFormField<String>);
      expect(dropdown, findsOneWidget);
      await tester.ensureVisible(find.text('Clothing type'));
      await tester.tap(find.text('Clothing type'));
      await tester.pumpAndSettle();
      expect(
        tester
            .widget<DropdownButton<String>>(find.byType(DropdownButton<String>))
            .items,
        hasLength(AddItemConfig.categories.first.types.length),
      );
    });

    testWidgets('tapping a category navigates to AddWardrobeItemScreen', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp.router(routerConfig: _addCategoryRouter),
      );

      await tester.ensureVisible(find.text('Tops'));
      await tester.tap(find.text('Tops'));
      await tester.pumpAndSettle();

      expect(find.text('Clothing type'), findsOneWidget);
      expect(find.text('Colour'), findsOneWidget);
      await tester.tap(find.text('Clothing type'));
      await tester.pumpAndSettle();
      expect(
        find.text(AddItemConfig.categories.first.types.first),
        findsOneWidget,
      );
    });

    testWidgets('tapping back button pops the screen', (
      WidgetTester tester,
    ) async {
      await tester.pumpWidget(
        MaterialApp(
          home: Builder(
            builder: (context) => TextButton(
              onPressed: () => Navigator.of(context).push(
                MaterialPageRoute<void>(
                  builder: (_) => const AddWardrobeCategoryScreen(),
                ),
              ),
              child: const Text('Open add clothes'),
            ),
          ),
        ),
      );
      await tester.tap(find.text('Open add clothes'));
      await tester.pumpAndSettle();
      await tester.tap(find.byIcon(Icons.arrow_back_rounded));
      await tester.pumpAndSettle();

      expect(find.text('Add manually'), findsNothing);
    });
  });
}
