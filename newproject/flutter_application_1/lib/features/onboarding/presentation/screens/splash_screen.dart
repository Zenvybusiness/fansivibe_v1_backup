import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

class SplashScreen extends StatefulWidget {
  const SplashScreen({super.key});

  @override
  State<SplashScreen> createState() => _SplashScreenState();
}

class _SplashScreenState extends State<SplashScreen> {
  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addPostFrameCallback((_) {
      // Storage is initialized before runApp. The entry guard resolves the
      // destination using the restored session or explicit local guest state.
      if (mounted) context.goNamed(RouteNames.entry);
    });
  }

  @override
  Widget build(BuildContext context) => const SplashBrand();
}

/// The launch presentation, also used for isolated visual review.
class SplashBrand extends StatelessWidget {
  const SplashBrand({super.key});

  @override
  Widget build(BuildContext context) {
    return AnnotatedRegion<SystemUiOverlayStyle>(
      value: SystemUiOverlayStyle.dark.copyWith(
        statusBarColor: Colors.transparent,
        systemNavigationBarColor: FansivibeColors.surface,
      ),
      child: Scaffold(
        body: SafeArea(
          child: Center(
            child: Semantics(
              header: true,
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  const Icon(
                    Icons.bolt_rounded,
                    size: 42,
                    color: FansivibeColors.primary,
                  ),
                  const SizedBox(height: 8),
                  Text(
                    'Fansivibe',
                    style: FansivibeTypography.headlineMediumWithFamily,
                  ),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }
}
