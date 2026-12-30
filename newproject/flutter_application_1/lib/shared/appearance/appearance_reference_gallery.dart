import 'package:fansivibe/core/config/app_config.dart';
import 'package:flutter/material.dart';

/// Shows only the eligible gallery returned beside an exact M4 recommendation.
class AppearanceReferenceGallery extends StatefulWidget {
  const AppearanceReferenceGallery({required this.reference, super.key});

  final Map<String, dynamic>? reference;

  @override
  State<AppearanceReferenceGallery> createState() =>
      _AppearanceReferenceGalleryState();
}

class _AppearanceReferenceGalleryState
    extends State<AppearanceReferenceGallery> {
  int _index = 0;

  @override
  Widget build(BuildContext context) {
    final gallery = widget.reference?['gallery'];
    if (gallery is! List || gallery.isEmpty) return const SizedBox.shrink();
    final images = gallery.whereType<Map<String, dynamic>>().toList()
      ..sort(
        (a, b) => ((a['sort_order'] as num?)?.toInt() ?? 0).compareTo(
          (b['sort_order'] as num?)?.toInt() ?? 0,
        ),
      );
    if (images.isEmpty) return const SizedBox.shrink();
    final index = _index.clamp(0, images.length - 1).toInt();
    final image = images[index];
    final path = image['url'] as String? ?? image['thumbnail_url'] as String?;
    if (path == null || path.isEmpty) return const SizedBox.shrink();
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          'Reference · ${widget.reference?['name'] ?? ''}',
          style: Theme.of(context).textTheme.titleSmall,
        ),
        const SizedBox(height: 8),
        SizedBox(
          height: 240,
          child: PageView.builder(
            itemCount: images.length,
            onPageChanged: (value) => setState(() => _index = value),
            itemBuilder: (context, i) {
              final itemPath =
                  images[i]['url'] as String? ??
                  images[i]['thumbnail_url'] as String?;
              if (itemPath == null || itemPath.isEmpty) {
                return const Center(
                  child: Icon(Icons.image_not_supported_outlined),
                );
              }
              return Image.network(
                Uri.parse(AppConfig.apiBaseUrl).resolve(itemPath).toString(),
                fit: BoxFit.contain,
                errorBuilder: (_, __, ___) =>
                    const Center(child: Icon(Icons.broken_image_outlined)),
              );
            },
          ),
        ),
        Center(
          child: Text(
            '${image['view_role'] ?? 'View'} · ${index + 1}/${images.length}',
          ),
        ),
      ],
    );
  }
}
