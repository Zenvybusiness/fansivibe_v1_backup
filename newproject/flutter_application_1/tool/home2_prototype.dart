import 'package:fansivibe/shared/theme/fansivibe_theme.dart';
import 'package:flutter/material.dart';

import 'home2_prototype/home.dart';

void main() => runApp(const HomePreviewApp());

class HomePreviewApp extends StatelessWidget {
  const HomePreviewApp({super.key});

  @override
  Widget build(BuildContext context) => MaterialApp(
    debugShowCheckedModeBanner: false,
    title: 'Fansivibe Home preview',
    theme: FansivibeTheme.lightTheme,
    home: const HomePreview(),
  );
}
