import 'dart:async';
import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;

import 'package:fansivibe/core/config/app_config.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';

/// Categories currently enabled for the staging/dev visual catalogue API.
/// Beard, grooming, clothing, and outfit categories remain intentionally disabled.
const Set<String> allowedVisualCatalogueCategories = {
  'hair',
  'accessories',
  'footwear',
};

/// Provenance metadata returned with a published visual catalogue record.
class VisualCatalogueProvenance {
  const VisualCatalogueProvenance({
    required this.provider,
    required this.sourcePageUrl,
    required this.licenseLabel,
    required this.licenseSourceUrl,
    required this.attributionText,
    required this.rightsStatus,
    this.reviewedAt,
  });

  factory VisualCatalogueProvenance.fromJson(Map<String, dynamic> json) {
    return VisualCatalogueProvenance(
      provider: (json['provider'] ?? '') as String,
      sourcePageUrl: (json['source_page_url'] ?? '') as String,
      licenseLabel: (json['license_label'] ?? '') as String,
      licenseSourceUrl: (json['license_source_url'] ?? '') as String,
      attributionText: (json['attribution_text'] ?? '') as String,
      rightsStatus: (json['rights_status'] ?? '') as String,
      reviewedAt: json['reviewed_at'] as String?,
    );
  }

  final String provider;
  final String sourcePageUrl;
  final String licenseLabel;
  final String licenseSourceUrl;
  final String attributionText;
  final String rightsStatus;
  final String? reviewedAt;
}

/// DTO for one approved, published record from `GET /v1/visual-catalogue`.
class VisualCatalogueRecord {
  const VisualCatalogueRecord({
    required this.assetId,
    required this.title,
    required this.categories,
    required this.tags,
    required this.creator,
    required this.qualityScore,
    required this.imageUrl,
    this.thumbnailUrl,
    required this.contentType,
    required this.provenance,
    required this.publicationStatus,
  });

  factory VisualCatalogueRecord.fromJson(Map<String, dynamic> json) {
    final rawCategories = json['categories'];
    final rawTags = json['tags'];
    final rawProvenance = json['provenance'];
    if (rawProvenance is! Map<String, dynamic>) {
      throw const FormatException('Missing visual catalogue provenance');
    }
    return VisualCatalogueRecord(
      assetId: json['asset_id'] as String,
      title: json['title'] as String,
      categories: rawCategories is List
          ? rawCategories.map((e) => e.toString()).toList(growable: false)
          : const <String>[],
      tags: rawTags is List
          ? rawTags.map((e) => e.toString()).toList(growable: false)
          : const <String>[],
      creator: (json['creator'] ?? '') as String,
      qualityScore: (json['quality_score'] as num?)?.toInt() ?? 0,
      imageUrl: json['image_url'] as String,
      thumbnailUrl: json['thumbnail_url'] as String?,
      contentType: (json['content_type'] ?? '') as String,
      provenance: VisualCatalogueProvenance.fromJson(rawProvenance),
      publicationStatus: (json['publication_status'] ?? '') as String,
    );
  }

  final String assetId;
  final String title;
  final List<String> categories;
  final List<String> tags;
  final String creator;
  final int qualityScore;
  final String imageUrl;
  final String? thumbnailUrl;
  final String contentType;
  final VisualCatalogueProvenance provenance;
  final String publicationStatus;
}

/// Envelope returned by `GET /v1/visual-catalogue`.
class VisualCataloguePage {
  const VisualCataloguePage({
    required this.total,
    required this.limit,
    required this.offset,
    required this.count,
    required this.records,
  });

  factory VisualCataloguePage.fromJson(Map<String, dynamic> json) {
    final rawRecords = json['records'];
    if (rawRecords is! List) {
      throw const FormatException('Missing visual catalogue records list');
    }
    return VisualCataloguePage(
      total: (json['total'] as num?)?.toInt() ?? 0,
      limit: (json['limit'] as num?)?.toInt() ?? 20,
      offset: (json['offset'] as num?)?.toInt() ?? 0,
      count: (json['count'] as num?)?.toInt() ?? rawRecords.length,
      records: rawRecords
          .map(
            (item) => VisualCatalogueRecord.fromJson(
              item as Map<String, dynamic>,
            ),
          )
          .toList(growable: false),
    );
  }

  final int total;
  final int limit;
  final int offset;
  final int count;
  final List<VisualCatalogueRecord> records;
}

/// Typed failure modes for [VisualCatalogueClient].
enum VisualCatalogueFailure {
  unauthorized,
  invalidInput,
  rateLimited,
  networkError,
  unsupportedCategory,
  unknown,
}

/// Typed result for [VisualCatalogueClient.getVisualCatalogue]. Never throws.
class VisualCatalogueResult {
  const VisualCatalogueResult._({this.page, this.failure});

  const VisualCatalogueResult.success(VisualCataloguePage page)
    : this._(page: page);

  const VisualCatalogueResult.failure(VisualCatalogueFailure failure)
    : this._(failure: failure);

  final VisualCataloguePage? page;
  final VisualCatalogueFailure? failure;

  bool get isSuccess => page != null;
}

/// Read-only HTTP client for the backend visual catalogue (`GET /v1/visual-catalogue`).
///
/// Consumes short-lived signed R2 URLs generated by the backend. Never holds
/// Pixabay or R2 credentials and never calls Pixabay directly.
class VisualCatalogueClient {
  VisualCatalogueClient({http.Client? client})
    : _client = client ?? http.Client();

  static String get baseUrl => AppConfig.resolvedApiBaseUrl;

  final http.Client _client;
  static const Duration _timeout = Duration(seconds: 12);

  Map<String, String> get _headers {
    if (AuthSession.isAuthenticated) {
      final token = AuthSession.token;
      if (token != null && token.isNotEmpty) {
        return {'Authorization': 'Bearer $token'};
      }
    }
    return const {};
  }

  /// Fetches approved, published visuals, optionally filtered by [category].
  ///
  /// Only `hair`, `accessories`, and `footwear` are allowed in this phase.
  /// Never throws.
  Future<VisualCatalogueResult> getVisualCatalogue({
    String? category,
    int limit = 20,
    int offset = 0,
  }) async {
    final cleanCategory = category?.trim().toLowerCase();
    if (cleanCategory != null &&
        cleanCategory.isNotEmpty &&
        !allowedVisualCatalogueCategories.contains(cleanCategory)) {
      return const VisualCatalogueResult.failure(
        VisualCatalogueFailure.unsupportedCategory,
      );
    }

    try {
      final base = Uri.parse(baseUrl);
      final query = <String, String>{
        if (cleanCategory != null && cleanCategory.isNotEmpty)
          'category': cleanCategory,
        'limit': '$limit',
        'offset': '$offset',
      };
      final uri = base.replace(
        pathSegments: [
          ...base.pathSegments.where((s) => s.isNotEmpty),
          'v1',
          'visual-catalogue',
        ],
        queryParameters: query,
      );

      final response = await _client
          .get(uri, headers: _headers)
          .timeout(_timeout);

      if (response.statusCode == 200) {
        try {
          final decoded = jsonDecode(response.body) as Map<String, dynamic>;
          return VisualCatalogueResult.success(
            VisualCataloguePage.fromJson(decoded),
          );
        } catch (error) {
          debugPrint('Visual catalogue: malformed 200 body: $error');
          return const VisualCatalogueResult.failure(
            VisualCatalogueFailure.networkError,
          );
        }
      }

      return VisualCatalogueResult.failure(_failureFor(response.statusCode));
    } catch (error) {
      debugPrint('Visual catalogue backend unreachable: $error');
      return const VisualCatalogueResult.failure(
        VisualCatalogueFailure.networkError,
      );
    }
  }

  VisualCatalogueFailure _failureFor(int statusCode) {
    switch (statusCode) {
      case 401:
        AuthSession.notifyUnauthorized();
        return VisualCatalogueFailure.unauthorized;
      case 422:
        return VisualCatalogueFailure.invalidInput;
      case 429:
        return VisualCatalogueFailure.rateLimited;
      default:
        return VisualCatalogueFailure.unknown;
    }
  }

  void dispose() => _client.close();
}
