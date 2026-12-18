import 'package:flutter/material.dart';

import '../../../../shared/theme/fansivibe_layout.dart';
import '../../../../shared/theme/fansivibe_radius.dart';
import '../../../../shared/theme/fansivibe_spacing.dart';
import '../../today_look.dart';

/// The displayed look and save payload must always refer to the same snapshot.
class LookDetails extends StatelessWidget {
  const LookDetails({
    super.key,
    required this.look,
    required this.title,
    required this.source,
  });

  final TodayLook look;
  final String title;
  final String source;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = theme.colorScheme;
    final textTheme = theme.textTheme;
    final weatherLabel = _resolveWeatherLabel(look.weather);
    final occasionLabel = _formatCode(look.occasion);
    final reasons = look.reasons
        .map((r) => r.trim())
        .where((r) => r.isNotEmpty)
        .toList();

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        _TodayLookHeroVisual(look: look),
        const SizedBox(height: FansivibeSpacing.md),
        Text(
          source,
          style: textTheme.labelSmall?.copyWith(
            color: colors.primary,
            fontWeight: FontWeight.w600,
            letterSpacing: 0.4,
          ),
        ),
        const SizedBox(height: FansivibeSpacing.xs),
        Text(
          title,
          style: textTheme.headlineMedium?.copyWith(color: colors.onSurface),
        ),
        if (weatherLabel != null || occasionLabel != null) ...[
          const SizedBox(height: FansivibeSpacing.sm),
          Wrap(
            spacing: FansivibeSpacing.sm,
            runSpacing: FansivibeSpacing.sm,
            children: [
              if (weatherLabel != null)
                _ContextChip(
                  icon: look.weather?.isRaining == true
                      ? Icons.umbrella_outlined
                      : Icons.wb_sunny_outlined,
                  label: weatherLabel,
                ),
              if (occasionLabel != null)
                _ContextChip(icon: Icons.event_outlined, label: occasionLabel),
            ],
          ),
        ],
        if (look.description.trim().isNotEmpty) ...[
          const SizedBox(height: FansivibeSpacing.md),
          Text(
            look.description.trim(),
            style: textTheme.bodyLarge?.copyWith(
              color: colors.onSurfaceVariant,
              height: 1.45,
            ),
          ),
        ],
        if (look.components.isNotEmpty) ...[
          const SizedBox(height: FansivibeSpacing.lg),
          Text(
            'Pieces in this look',
            style: textTheme.titleMedium?.copyWith(
              color: colors.onSurface,
              fontWeight: FontWeight.w600,
            ),
          ),
          const SizedBox(height: FansivibeSpacing.sm),
          for (var i = 0; i < look.components.length; i++) ...[
            if (i > 0) const SizedBox(height: FansivibeSpacing.sm),
            _WardrobePieceRow(piece: look.components[i]),
          ],
        ],
        if (reasons.isNotEmpty) ...[
          const SizedBox(height: FansivibeSpacing.lg),
          Container(
            width: double.infinity,
            padding: const EdgeInsets.all(FansivibeSpacing.md),
            decoration: BoxDecoration(
              color: colors.surfaceContainerLow,
              borderRadius: FansivibeRadius.smdBorder,
              border: Border.all(color: colors.outlineVariant),
            ),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  'Why it works',
                  style: textTheme.titleMedium?.copyWith(
                    color: colors.onSurface,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                const SizedBox(height: FansivibeSpacing.sm),
                for (var i = 0; i < reasons.length; i++) ...[
                  if (i > 0) const SizedBox(height: FansivibeSpacing.xs + 2),
                  Row(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Padding(
                        padding: const EdgeInsets.only(top: 2),
                        child: Icon(
                          Icons.check_circle_outline_rounded,
                          size: 16,
                          color: colors.primary,
                        ),
                      ),
                      const SizedBox(width: FansivibeSpacing.sm),
                      Expanded(
                        child: Text(
                          reasons[i],
                          style: textTheme.bodyMedium?.copyWith(
                            color: colors.onSurface,
                            height: 1.4,
                          ),
                        ),
                      ),
                    ],
                  ),
                ],
              ],
            ),
          ),
        ],
      ],
    );
  }
}

class _TodayLookHeroVisual extends StatelessWidget {
  const _TodayLookHeroVisual({required this.look});

  final TodayLook look;

  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    final componentUrls = look.components
        .map((c) => c.imageUrl?.trim())
        .whereType<String>()
        .where(_isValidImageSource)
        .take(4)
        .toList();
    final primaryUrl = _isValidImageSource(look.imageUrl)
        ? look.imageUrl!.trim()
        : null;

    Widget buildComposition() {
      if (componentUrls.isEmpty) {
        return const _LookImagePlaceholder(
          label: 'Wardrobe preview unavailable',
          iconSize: 40,
        );
      }
      if (componentUrls.length == 1) {
        return _LookPhoto(
          url: componentUrls.first,
          fallback: const _LookImagePlaceholder(
            label: 'Wardrobe preview unavailable',
            iconSize: 40,
          ),
        );
      }
      if (componentUrls.length <= 3) {
        return Row(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            for (var i = 0; i < componentUrls.length; i++) ...[
              if (i > 0)
                Container(width: 2, color: colors.surfaceContainerLowest),
              Expanded(
                child: _LookPhoto(
                  url: componentUrls[i],
                  fallback: const _LookImagePlaceholder(iconSize: 28),
                ),
              ),
            ],
          ],
        );
      }
      return Column(
        children: [
          Expanded(
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Expanded(
                  child: _LookPhoto(
                    url: componentUrls[0],
                    fallback: const _LookImagePlaceholder(iconSize: 24),
                  ),
                ),
                Container(width: 2, color: colors.surfaceContainerLowest),
                Expanded(
                  child: _LookPhoto(
                    url: componentUrls[1],
                    fallback: const _LookImagePlaceholder(iconSize: 24),
                  ),
                ),
              ],
            ),
          ),
          Container(height: 2, color: colors.surfaceContainerLowest),
          Expanded(
            child: Row(
              crossAxisAlignment: CrossAxisAlignment.stretch,
              children: [
                Expanded(
                  child: _LookPhoto(
                    url: componentUrls[2],
                    fallback: const _LookImagePlaceholder(iconSize: 24),
                  ),
                ),
                Container(width: 2, color: colors.surfaceContainerLowest),
                Expanded(
                  child: _LookPhoto(
                    url: componentUrls[3],
                    fallback: const _LookImagePlaceholder(iconSize: 24),
                  ),
                ),
              ],
            ),
          ),
        ],
      );
    }

    final content = primaryUrl != null
        ? _LookPhoto(url: primaryUrl, fallback: buildComposition())
        : buildComposition();

    return Semantics(
      image: true,
      label: '${look.title} outfit preview',
      child: Container(
        decoration: BoxDecoration(
          color: colors.surfaceContainerLow,
          borderRadius: FansivibeRadius.baseBorder,
          border: Border.all(color: colors.outlineVariant),
        ),
        clipBehavior: Clip.antiAlias,
        child: AspectRatio(
          aspectRatio: FansivibeLayout.editorialAspectRatio,
          child: content,
        ),
      ),
    );
  }
}

class _WardrobePieceRow extends StatelessWidget {
  const _WardrobePieceRow({required this.piece});

  final TodayLookComponent piece;

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);
    final colors = theme.colorScheme;
    final textTheme = theme.textTheme;
    final categoryLabel = _formatCode(piece.category) ?? piece.category;
    final details = <String>[
      if (categoryLabel.isNotEmpty) categoryLabel,
      if (piece.color.trim().isNotEmpty)
        _formatCode(piece.color) ?? piece.color,
      if (piece.material != null && piece.material!.trim().isNotEmpty)
        _formatCode(piece.material!) ?? piece.material!,
    ];

    return Container(
      padding: const EdgeInsets.all(FansivibeSpacing.sm),
      decoration: BoxDecoration(
        color: colors.surfaceContainerLow,
        borderRadius: FansivibeRadius.smdBorder,
        border: Border.all(color: colors.outlineVariant),
      ),
      child: Row(
        children: [
          ClipRRect(
            borderRadius: FansivibeRadius.smBorder,
            child: SizedBox(
              width: 56,
              height: 56,
              child: DecoratedBox(
                decoration: BoxDecoration(color: colors.surfaceContainer),
                child: _isValidImageSource(piece.imageUrl)
                    ? _LookPhoto(
                        url: piece.imageUrl!.trim(),
                        fallback: const _LookImagePlaceholder(iconSize: 22),
                      )
                    : const _LookImagePlaceholder(iconSize: 22),
              ),
            ),
          ),
          const SizedBox(width: FansivibeSpacing.sm + 4),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              mainAxisSize: MainAxisSize.min,
              children: [
                Text(
                  piece.name,
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: textTheme.bodyLarge?.copyWith(
                    color: colors.onSurface,
                    fontWeight: FontWeight.w600,
                  ),
                ),
                if (details.isNotEmpty) ...[
                  const SizedBox(height: 2),
                  Text(
                    details.join(' · '),
                    maxLines: 2,
                    overflow: TextOverflow.ellipsis,
                    style: textTheme.bodyMedium?.copyWith(
                      color: colors.onSurfaceVariant,
                      fontSize: 13,
                    ),
                  ),
                ],
              ],
            ),
          ),
        ],
      ),
    );
  }
}

class _ContextChip extends StatelessWidget {
  const _ContextChip({required this.icon, required this.label});

  final IconData icon;
  final String label;

  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    final textTheme = Theme.of(context).textTheme;
    return Container(
      padding: const EdgeInsets.symmetric(
        horizontal: FansivibeSpacing.sm + 2,
        vertical: FansivibeSpacing.xs + 2,
      ),
      decoration: BoxDecoration(
        color: colors.surfaceContainerLow,
        borderRadius: FansivibeRadius.fullBorder,
        border: Border.all(color: colors.outlineVariant),
      ),
      child: Row(
        mainAxisSize: MainAxisSize.min,
        children: [
          Icon(icon, size: 15, color: colors.primary),
          const SizedBox(width: FansivibeSpacing.xs + 2),
          Flexible(
            child: Text(
              label,
              style: textTheme.labelSmall?.copyWith(
                color: colors.onSurface,
                fontWeight: FontWeight.w500,
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _LookPhoto extends StatelessWidget {
  const _LookPhoto({required this.url, required this.fallback});

  final String url;
  final Widget fallback;

  @override
  Widget build(BuildContext context) {
    if (url.startsWith('assets/')) {
      return Image.asset(
        url,
        fit: BoxFit.cover,
        errorBuilder: (_, _, _) => fallback,
      );
    }
    return Image.network(
      url,
      fit: BoxFit.cover,
      errorBuilder: (_, _, _) => fallback,
    );
  }
}

class _LookImagePlaceholder extends StatelessWidget {
  const _LookImagePlaceholder({this.label, required this.iconSize});

  final String? label;
  final double iconSize;

  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    final textTheme = Theme.of(context).textTheme;
    return ColoredBox(
      color: colors.surfaceContainerLow,
      child: Center(
        child: Padding(
          padding: const EdgeInsets.all(FansivibeSpacing.sm),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Icon(
                Icons.checkroom_outlined,
                size: iconSize,
                color: colors.onSurfaceVariant,
              ),
              if (label != null) ...[
                const SizedBox(height: FansivibeSpacing.xs),
                Text(
                  label!,
                  textAlign: TextAlign.center,
                  style: textTheme.labelSmall?.copyWith(
                    color: colors.onSurfaceVariant,
                  ),
                ),
              ],
            ],
          ),
        ),
      ),
    );
  }
}

bool _isValidImageSource(String? url) {
  if (url == null) return false;
  final trimmed = url.trim();
  if (trimmed.isEmpty) return false;
  if (trimmed.startsWith('assets/')) return true;
  return Uri.tryParse(trimmed)?.scheme == 'https';
}

String? _resolveWeatherLabel(TodayLookWeather? weather) {
  if (weather == null) return null;
  final summary = weather.summary?.trim();
  if (summary != null && summary.isNotEmpty) return summary;
  final parts = <String>[];
  if (weather.temperatureC != null) {
    parts.add('${weather.temperatureC!.round()}°C');
  } else if (weather.temperatureF != null) {
    parts.add('${weather.temperatureF!.round()}°F');
  }
  final condition = weather.condition?.trim();
  if (condition != null && condition.isNotEmpty) {
    parts.add(condition);
  }
  final city = weather.city?.trim();
  if (city != null && city.isNotEmpty) {
    parts.add(city);
  }
  if (parts.isEmpty) return null;
  return parts.join(' · ');
}

String? _formatCode(String? raw) {
  if (raw == null) return null;
  final cleaned = raw.trim().replaceAll('_', ' ');
  if (cleaned.isEmpty) return null;
  return '${cleaned[0].toUpperCase()}${cleaned.substring(1)}';
}
