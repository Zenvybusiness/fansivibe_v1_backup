import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';
import 'package:fansivibe/shared/utils/local_storage.dart';

class CameraPermissionScreen extends StatelessWidget {
  const CameraPermissionScreen({super.key});

  void _choose(BuildContext context, String source) {
    context.pushNamed(RouteNames.photoCapture, extra: {'source': source});
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Style assessment')),
      body: SafeArea(
        child: SingleChildScrollView(
          padding: const EdgeInsets.fromLTRB(20, 16, 20, 32),
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 440),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Semantics(
                    header: true,
                    child: Text(
                      'Start with a photo?',
                      style: FansivibeTypography.headlineMediumWithFamily,
                    ),
                  ),
                  const SizedBox(height: 8),
                  const Text(
                    'An optional photo can give you styling observations about what’s visible.',
                  ),
                  const SizedBox(height: 20),
                  Container(
                    padding: const EdgeInsets.all(16),
                    decoration: BoxDecoration(
                      color: FansivibeColors.primaryContainer,
                      borderRadius: FansivibeRadius.mdBorder,
                    ),
                    child: const Text(
                      'You’ll review your photo before submitting it. You can continue with style choices or skip this step.',
                    ),
                  ),
                  const SizedBox(height: 20),
                  FansiButton.primary(
                    label: 'Use camera',
                    icon: Icons.camera_alt_outlined,
                    onPressed: () => _choose(context, 'camera'),
                  ),
                  const SizedBox(height: 8),
                  FansiButton.secondary(
                    label: 'Choose from Gallery',
                    icon: Icons.photo_library_outlined,
                    onPressed: () => _choose(context, 'gallery'),
                  ),
                  const SizedBox(height: 12),
                  FansiButton.secondary(
                    label: 'Choose a style instead',
                    onPressed: () => context.pushNamed(
                      RouteNames.vibeSelect,
                      extra: {'photoPath': false, 'vibeRequired': false},
                    ),
                  ),
                  FansiButton.tertiary(
                    label: 'Skip for now',
                    onPressed: () {
                      if (!AuthSession.isAuthenticated) {
                        LocalStorage.savedLocally = true;
                      }
                      context.goNamed(RouteNames.home);
                    },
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
