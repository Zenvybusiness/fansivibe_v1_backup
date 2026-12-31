import 'package:flutter/material.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_radius.dart';

/// One authorized, customer-safe conditional guidance statement from DQ-02B.
///
/// Internal governance fields (`doc_id`, `version`, `claim_id`, signatures,
/// trust config) are intentionally excluded from customer presentation.
class ConditionalGuidanceClaim {
  const ConditionalGuidanceClaim({
    required this.statement,
    required this.support,
    this.limitations,
  });

  final String statement;
  final String support;
  final String? limitations;

  static ConditionalGuidanceClaim? tryParse(Object? raw) {
    if (raw is! Map) return null;
    if (raw['receipt_purpose'] != 'conditional_guidance') return null;
    final statement = raw['statement'];
    if (statement is! String || statement.trim().isEmpty) return null;
    final support = raw['support'];
    if (support != 'supported' && support != 'limited') return null;
    final limitations = raw['limitations'];
    final cleanLimitations =
        (limitations is String && limitations.trim().isNotEmpty)
        ? limitations.trim()
        : null;
    return ConditionalGuidanceClaim(
      statement: statement.trim(),
      support: support as String,
      limitations: cleanLimitations,
    );
  }
}

/// Optional DQ-02B explanation sidecar attached by the backend.
///
/// Parses both existing response shapes without modifying recommendations,
/// scores, rankings, or feasibility assessments:
/// - Hairstyle (`analysis.py`): `appearanceGuidance: {purpose, claims, unknownInformation}`
/// - Grooming (`grooming_guidance.py`): top-level `conditional_guidance`, `unknown_information`
class ConditionalGuidance {
  const ConditionalGuidance({
    this.claims = const [],
    this.unknownInformation = const [],
  });

  final List<ConditionalGuidanceClaim> claims;
  final List<String> unknownInformation;

  bool get isEmpty => claims.isEmpty && unknownInformation.isEmpty;

  static ConditionalGuidance? fromHairstyleResult(Map<String, dynamic> result) {
    final raw = result['appearanceGuidance'];
    if (raw is! Map) return null;
    if (raw['purpose'] != 'conditional_guidance') return null;
    return _fromParts(
      rawClaims: raw['claims'],
      rawUnknown: raw['unknownInformation'] ?? raw['unknown_information'],
    );
  }

  static ConditionalGuidance? fromGroomingResponse(Map<String, dynamic> json) {
    final rawClaims = json['conditional_guidance'];
    final rawUnknown = json['unknown_information'];
    if (rawClaims == null && rawUnknown == null) {
      return fromHairstyleResult(json);
    }
    return _fromParts(rawClaims: rawClaims, rawUnknown: rawUnknown);
  }

  static ConditionalGuidance? _fromParts({
    required Object? rawClaims,
    required Object? rawUnknown,
  }) {
    final claims = <ConditionalGuidanceClaim>[];
    if (rawClaims is List) {
      for (final item in rawClaims) {
        final parsed = ConditionalGuidanceClaim.tryParse(item);
        if (parsed != null) claims.add(parsed);
      }
    }
    final unknown = <String>[];
    if (rawUnknown is List) {
      for (final item in rawUnknown) {
        if (item is String && item.trim().isNotEmpty) {
          unknown.add(item.trim());
        }
      }
    }
    if (claims.isEmpty && unknown.isEmpty) return null;
    return ConditionalGuidance(
      claims: List.unmodifiable(claims),
      unknownInformation: List.unmodifiable(unknown),
    );
  }
}

/// Renders backend-authorized conditional guidance separately from confirmed
/// recommendations and assessments. Renders nothing when absent or empty.
class ConditionalGuidanceSection extends StatelessWidget {
  const ConditionalGuidanceSection({required this.guidance, super.key});

  final ConditionalGuidance? guidance;

  @override
  Widget build(BuildContext context) {
    final data = guidance;
    if (data == null || data.isEmpty) return const SizedBox.shrink();
    final theme = Theme.of(context);
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: FansivibeColors.surfaceContainerLow,
        borderRadius: FansivibeRadius.baseBorder,
        border: Border.all(color: FansivibeColors.outlineVariant),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            children: [
              Icon(
                Icons.info_outline_rounded,
                size: 16,
                color: FansivibeColors.textSecondary,
              ),
              const SizedBox(width: 8),
              Expanded(
                child: Text(
                  'Conditional guidance',
                  style: theme.textTheme.titleSmall?.copyWith(
                    color: FansivibeColors.textPrimary,
                    fontWeight: FontWeight.w600,
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 4),
          Text(
            'General styling notes separate from your ranked recommendation.',
            style: theme.textTheme.bodySmall?.copyWith(
              color: FansivibeColors.textSecondary,
            ),
          ),
          if (data.claims.isNotEmpty) ...[
            const SizedBox(height: 12),
            for (var i = 0; i < data.claims.length; i++) ...[
              if (i > 0) const SizedBox(height: 10),
              Text(
                data.claims[i].statement,
                style: theme.textTheme.bodyMedium?.copyWith(
                  color: FansivibeColors.textPrimary,
                ),
              ),
              if (data.claims[i].limitations != null) ...[
                const SizedBox(height: 4),
                Text(
                  data.claims[i].limitations!,
                  style: theme.textTheme.bodySmall?.copyWith(
                    color: FansivibeColors.textSecondary,
                  ),
                ),
              ],
            ],
          ],
          if (data.unknownInformation.isNotEmpty) ...[
            const SizedBox(height: 12),
            Text(
              'Unknown information (not confirmed)',
              style: theme.textTheme.labelMedium?.copyWith(
                color: FansivibeColors.textSecondary,
                fontWeight: FontWeight.w600,
              ),
            ),
            const SizedBox(height: 6),
            Wrap(
              spacing: 6,
              runSpacing: 6,
              children: [
                for (final item in data.unknownInformation)
                  Container(
                    padding: const EdgeInsets.symmetric(
                      horizontal: 8,
                      vertical: 4,
                    ),
                    decoration: BoxDecoration(
                      color: FansivibeColors.surfaceContainerHigh,
                      borderRadius: BorderRadius.circular(6),
                    ),
                    child: Text(
                      _formatUnknownLabel(item),
                      style: theme.textTheme.bodySmall?.copyWith(
                        color: FansivibeColors.textSecondary,
                      ),
                    ),
                  ),
              ],
            ),
          ],
        ],
      ),
    );
  }
}

String _formatUnknownLabel(String raw) {
  final cleaned = raw.replaceAll(RegExp(r'[._]'), ' ').trim();
  if (cleaned.isEmpty) return raw;
  return cleaned[0].toUpperCase() + cleaned.substring(1);
}
