import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/grooming/data/grooming_guidance_models.dart';
import 'package:fansivibe/features/grooming/data/grooming_mock_data.dart'
    hide GroomingAnalysisResult;
import 'package:fansivibe/features/grooming/data/grooming_models.dart'
    show GroomingAnalysisResult;
import 'package:fansivibe/features/grooming/presentation/widgets/grooming_widgets.dart';
import 'package:fansivibe/features/learning/domain/learning_service.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/utils/guest_mode.dart';

class GroomingInputScreen extends StatefulWidget {
  const GroomingInputScreen({
    super.key,
    this.journey = 'beard',
    this.fetchFacialProfile,
    this.isolatedGuidance = false,
  });

  final String journey;
  final bool isolatedGuidance;

  /// Optional override for fetching the shared facial profile assessment
  /// (`GET /v1/users/me/facial-profile?journey=<journey>`).
  final Future<FacialProfileState?> Function(String journey)?
  fetchFacialProfile;

  @override
  State<GroomingInputScreen> createState() => _GroomingInputScreenState();
}

class _GroomingInputScreenState extends State<GroomingInputScreen> {
  late String _journey;
  String? _selectedFaceShape;
  String? _selectedBeardStyle;
  String? _selectedDensity;
  String? _selectedColor;
  String? _selectedGuidanceObjective;
  String? _selectedGuidanceProfile;
  String? _guidanceMode;
  String? _improvement;
  bool _keepMoustache = false;

  static const _profiles = {
    'grooming-full-beard': 'Full Beard',
    'grooming-short-boxed-beard': 'Short Boxed Beard',
    'grooming-classic-goatee': 'Classic Goatee',
    'grooming-stubble': 'Stubble',
    'grooming-sideburns': 'Sideburns',
    'grooming-mutton-chops': 'Mutton Chops',
    'grooming-clean-shaven': 'Clean-shaven',
  };
  static const _objectives = {
    'clean_shaven': 'Clean-shaven appearance',
    'retained_stubble': 'Stubble maintenance',
    'selective_removal': 'Selective facial hair management',
    'eyebrow_refinement': 'Eyebrow refinement',
    'sideburn_refinement': 'Sideburn refinement',
    'neckline_refinement': 'Neckline refinement',
    'skin_comfort': 'Skin comfort',
  };

  bool _reusedSavedFaceShape = false;
  FacialProfileState? _facialProfileState;

  bool get _isTestMode {
    final bindingType = WidgetsBinding.instance.runtimeType.toString();
    return bindingType.contains('TestWidgetsFlutterBinding');
  }

  @override
  void initState() {
    super.initState();
    _journey = widget.journey;
    if (widget.isolatedGuidance) return;
    final savedShape = LearningService.instance.face?.faceShape
        ?.trim()
        .toLowerCase();
    if (savedShape != null && savedShape.isNotEmpty) {
      final matchesOption = GroomingOption.faceShapeOptions.any(
        (opt) => opt.id.toLowerCase() == savedShape,
      );
      if (matchesOption) {
        _selectedFaceShape = savedShape;
        _reusedSavedFaceShape = true;
      }
    }
    _loadFacialProfileAssessment(_journey);
  }

  /// Fetches the journey-specific shared facial profile assessment so this
  /// screen reuses the same canonical face shape and reports honestly when
  /// the saved evidence is missing or outdated.
  Future<void> _loadFacialProfileAssessment(String journey) async {
    if (isGuestUser) return;
    if (_isTestMode && widget.fetchFacialProfile == null) return;
    try {
      final state = await (widget.fetchFacialProfile != null
          ? widget.fetchFacialProfile!(journey)
          : UserProfileRepositoryImpl().fetchFacialProfile(journey: journey));
      if (!mounted || state == null || _journey != journey) return;
      // A customer-protected M2 scalar outranks the facial subject.
      final shape = state.resolvedFaceShape?.trim().toLowerCase();
      final matchesOption =
          shape != null &&
          shape.isNotEmpty &&
          GroomingOption.faceShapeOptions.any(
            (opt) => opt.id.toLowerCase() == shape,
          );
      setState(() {
        _facialProfileState = state;
        if (matchesOption) {
          _selectedFaceShape = shape;
          _reusedSavedFaceShape = true;
        }
      });
    } catch (_) {}
  }

  bool get _showFacialProfileBanner {
    final assessment = _facialProfileState?.assessment;
    if (assessment == null || !_reusedSavedFaceShape) return false;
    return _selectedFaceShape != null &&
        (assessment.canReuseFacialProfile || assessment.needsFacialScan);
  }

  void _analyze() {
    if (widget.isolatedGuidance) {
      final beard = _journey == 'beard';
      final profile = _selectedGuidanceProfile;
      final objective = _selectedGuidanceObjective;
      if ((beard && profile == null) || (!beard && objective == null)) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(
            content: Text('Choose a profile or grooming goal to continue.'),
          ),
        );
        return;
      }
      final mode = _guidanceMode;
      context.pushNamed(
        RouteNames.groomingProcessing,
        extra: GroomingGuidanceRequest(
          journey: beard
              ? GuidanceJourney.beard
              : mode == 'routine'
              ? GuidanceJourney.composed
              : mode != null
              ? GuidanceJourney.supporting
              : GuidanceJourney.grooming,
          profiles: beard ? [profile!] : const [],
          objective: beard ? null : mode ?? objective,
          context: {
            if (beard && _keepMoustache) 'protected': ['moustache'],
            if (beard && _improvement != null) 'desired': [_improvement],
            if (!beard && mode == 'routine') 'activities': [objective],
            if (!beard && mode != null && mode != 'routine')
              'requested_activity': objective,
          },
        ),
      );
      return;
    }
    // Guests run the synchronous ephemeral analysis (D-01) over the
    // request profile collected below — the same processing navigation
    // as the authenticated path. Account gating happens only at Save.
    // Every field is user-chosen: never invent defaults (no silent 'oval').
    final missingBeardInputs =
        _journey == 'beard' &&
        (_selectedBeardStyle == null ||
            _selectedDensity == null ||
            _selectedColor == null);
    if (_selectedFaceShape == null || missingBeardInputs) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(
          content: Text(
            missingBeardInputs
                ? 'Select your face shape, beard style, density and color to continue.'
                : 'Select your face shape to continue.',
          ),
          behavior: SnackBarBehavior.floating,
        ),
      );
      return;
    }
    final faceShape = _selectedFaceShape!;

    context.pushNamed(
      RouteNames.groomingProcessing,
      extra: <String, String>{
        'journey': _journey,
        'faceShape': faceShape,
        'beardStyle': _journey == 'beard' ? _selectedBeardStyle ?? '' : '',
        'beardDensity': _journey == 'beard' ? _selectedDensity ?? '' : '',
        'beardColor': _journey == 'beard' ? _selectedColor ?? '' : '',
      },
    );
  }

  List<Widget> _guidanceInputs() {
    final beard = _journey == 'beard';
    final options = beard ? _profiles : _objectives;
    return [
      GroomingOptionSection(
        title: beard ? 'Beard profile' : 'Grooming goal',
        subtitle: beard
            ? 'Choose a profile to assess'
            : 'Choose the area you want to work on',
        options: [
          for (final option in options.entries)
            GroomingOption(
              id: option.key,
              label: option.value,
              description: '',
              icon: beard ? Icons.face_rounded : Icons.spa_outlined,
            ),
        ],
        selectedId: beard
            ? _selectedGuidanceProfile
            : _selectedGuidanceObjective,
        onSelected: (id) => setState(() {
          if (beard) {
            _selectedGuidanceProfile = id;
          } else {
            _selectedGuidanceObjective = id;
            _guidanceMode = null;
          }
        }),
      ),
      if (beard) ...[
        const SizedBox(height: 16),
        DropdownButtonFormField<String>(
          initialValue: _improvement,
          decoration: const InputDecoration(
            labelText: 'Desired improvement (optional)',
          ),
          items: const [
            DropdownMenuItem(
              value: 'natural_outline',
              child: Text('Natural outline'),
            ),
            DropdownMenuItem(
              value: 'jaw_definition',
              child: Text('More visible jaw outline'),
            ),
            DropdownMenuItem(
              value: 'fuller_appearance',
              child: Text('Fuller appearance'),
            ),
          ],
          onChanged: (value) => setState(() => _improvement = value),
        ),
        CheckboxListTile(
          title: const Text('Keep my moustache'),
          value: _keepMoustache,
          onChanged: (value) => setState(() => _keepMoustache = value == true),
          contentPadding: EdgeInsets.zero,
        ),
      ],
      if (!beard &&
          _selectedGuidanceObjective != null &&
          _selectedGuidanceObjective != 'skin_comfort') ...[
        const SizedBox(height: 16),
        DropdownButtonFormField<String>(
          key: ValueKey(_selectedGuidanceObjective),
          initialValue: _guidanceMode ?? 'action',
          decoration: const InputDecoration(labelText: 'Type of guidance'),
          items: [
            const DropdownMenuItem(
              value: 'action',
              child: Text('Selected activity'),
            ),
            const DropdownMenuItem(value: 'routine', child: Text('Routine')),
            const DropdownMenuItem(value: 'tools', child: Text('Tools')),
            if (const [
              'clean_shaven',
              'retained_stubble',
              'selective_removal',
            ].contains(_selectedGuidanceObjective))
              const DropdownMenuItem(
                value: 'products',
                child: Text('Products'),
              ),
            const DropdownMenuItem(
              value: 'practical_constraints',
              child: Text('Practical considerations'),
            ),
          ],
          onChanged: (value) =>
              setState(() => _guidanceMode = value == 'action' ? null : value),
        ),
      ],
    ];
  }

  /// Resume banner for the stashed guest result (D-01): explicit View
  /// restores the exact snapshot for replay, Dismiss clears the slot.
  /// Renders only when this feature's snapshot is stashed.
  Widget _buildPendingResultBanner(BuildContext context) {
    final pending = peekPendingEphemeralResult();
    if (pending == null || pending.feature != EphemeralFeature.grooming) {
      return const SizedBox.shrink();
    }
    final snapshot = pending.snapshot;
    return Column(
      children: [
        PendingEphemeralResultBanner(
          title: 'Your grooming analysis is saved',
          message:
              'Your recent guest analysis is on this device. View it any time — sign in to save it to your profile.',
          onView: () {
            try {
              final result = GroomingAnalysisResult.fromSnapshot(snapshot);
              if (!context.mounted) return;
              context.pushNamed(RouteNames.groomingResult, extra: result);
            } catch (_) {
              clearPendingEphemeralResult();
              if (!context.mounted) return;
              ScaffoldMessenger.of(context).showSnackBar(
                const SnackBar(
                  content: Text(
                    'The saved result was unreadable. Please run a new analysis.',
                  ),
                  behavior: SnackBarBehavior.floating,
                ),
              );
            }
          },
          onDismiss: () {
            clearPendingEphemeralResult();
            if (mounted) setState(() {});
          },
        ),
        const SizedBox(height: 12),
      ],
    );
  }

  @override
  Widget build(BuildContext context) {
    final theme = Theme.of(context);

    return Scaffold(
      backgroundColor: theme.scaffoldBackgroundColor,
      appBar: AppBar(
        title: const Text('Beard / Glasses'),
        leading: IconButton(
          icon: Icon(
            Icons.arrow_back_rounded,
            color: FansivibeColors.textPrimary,
          ),
          onPressed: () => Navigator.of(context).pop(),
        ),
      ),
      body: SafeArea(
        child: LayoutBuilder(
          builder: (context, constraints) {
            final maxWidth = constraints.maxWidth;
            final horizontalPadding = maxWidth > 600 ? 48.0 : 20.0;
            final contentMaxWidth = maxWidth > 600 ? 520.0 : double.infinity;

            return SingleChildScrollView(
              physics: const BouncingScrollPhysics(),
              child: Center(
                child: ConstrainedBox(
                  constraints: BoxConstraints(maxWidth: contentMaxWidth),
                  child: Padding(
                    padding: EdgeInsets.symmetric(
                      horizontal: horizontalPadding,
                    ),
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const SizedBox(height: 8),

                        if (!widget.isolatedGuidance)
                          _buildPendingResultBanner(context),

                        if (_showFacialProfileBanner)
                          Container(
                            key: const Key(
                              'grooming_reused_facial_profile_banner',
                            ),
                            width: double.infinity,
                            margin: const EdgeInsets.only(bottom: 12),
                            padding: const EdgeInsets.all(12),
                            decoration: BoxDecoration(
                              color: FansivibeColors.surface,
                              borderRadius: BorderRadius.circular(12),
                              border: Border.all(
                                color: FansivibeColors.accentGold.withValues(
                                  alpha: 0.35,
                                ),
                              ),
                            ),
                            child: Text(
                              (_facialProfileState
                                          ?.assessment
                                          .needsFacialScan ??
                                      false)
                                  ? 'Your saved facial profile needs a fresh face scan for the most accurate grooming suggestions. You can still choose your preferences below.'
                                  : 'Reusing your saved facial profile ($_selectedFaceShape). Choose your beard and grooming preferences below.',
                              style: theme.textTheme.bodySmall?.copyWith(
                                color: FansivibeColors.textSecondary,
                              ),
                            ),
                          ),

                        Text(
                          'Grooming Profile',
                          style: theme.textTheme.displayLarge?.copyWith(
                            fontWeight: FontWeight.bold,
                            color: FansivibeColors.textPrimary,
                            fontSize: 28,
                          ),
                        ),
                        const SizedBox(height: 4),
                        Text(
                          widget.isolatedGuidance
                              ? 'Choose what you want to assess. You can add details as needed.'
                              : 'Tell us about your features for personalized grooming suggestions',
                          style: theme.textTheme.bodyLarge?.copyWith(
                            color: FansivibeColors.textSecondary,
                          ),
                        ),

                        const SizedBox(height: 28),

                        GroomingOptionSection(
                          title: 'Journey',
                          subtitle: 'Which suggestion are you looking for?',
                          options: GroomingOption.journeyOptions,
                          selectedId: _journey,
                          onSelected: (id) {
                            setState(() {
                              _journey = id;
                              _facialProfileState = null;
                            });
                            if (!widget.isolatedGuidance) {
                              _loadFacialProfileAssessment(id);
                            }
                          },
                        ),

                        const SizedBox(height: 24),

                        if (widget.isolatedGuidance)
                          ..._guidanceInputs()
                        else ...[
                          GroomingOptionSection(
                            title: 'Face Shape',
                            subtitle: 'What is your face shape?',
                            options: GroomingOption.faceShapeOptions,
                            selectedId: _selectedFaceShape,
                            onSelected: (id) =>
                                setState(() => _selectedFaceShape = id),
                          ),

                          const SizedBox(height: 24),

                          GroomingOptionSection(
                            title: 'Beard Style',
                            subtitle: 'Which style interests you?',
                            options: GroomingOption.beardStyleOptions,
                            selectedId: _selectedBeardStyle,
                            onSelected: (id) =>
                                setState(() => _selectedBeardStyle = id),
                          ),

                          const SizedBox(height: 24),

                          GroomingOptionSection(
                            title: 'Beard Density',
                            subtitle: 'How thick is your facial hair?',
                            options: GroomingOption.densityOptions,
                            selectedId: _selectedDensity,
                            onSelected: (id) =>
                                setState(() => _selectedDensity = id),
                          ),

                          const SizedBox(height: 24),

                          GroomingOptionSection(
                            title: 'Beard Color',
                            subtitle: 'What is your facial hair color?',
                            options: GroomingOption.colorOptions,
                            selectedId: _selectedColor,
                            onSelected: (id) =>
                                setState(() => _selectedColor = id),
                          ),
                        ],
                        const SizedBox(height: 32),

                        FansiButton.primary(
                          label: 'Analyze Style',
                          icon: Icons.auto_awesome_rounded,
                          onPressed: _analyze,
                        ),

                        const SizedBox(height: 32),
                      ],
                    ),
                  ),
                ),
              ),
            );
          },
        ),
      ),
    );
  }
}
