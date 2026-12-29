import 'dart:typed_data';

import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:image_picker/image_picker.dart';
import 'package:fansivibe/app/router/route_names.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_context_questions.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey.dart';
import 'package:fansivibe/features/onboarding/domain/onboarding_journey_controller.dart';
import 'package:fansivibe/features/onboarding/presentation/onboarding_journey_scope.dart';
import 'package:fansivibe/features/onboarding/presentation/widgets/onboarding_v2_shared.dart';
import 'package:fansivibe/shared/components/fansi_button.dart';
import 'package:fansivibe/shared/components/fansivibe_card.dart';
import 'package:fansivibe/shared/theme/fansivibe_colors.dart';
import 'package:fansivibe/shared/theme/fansivibe_spacing.dart';
import 'package:fansivibe/shared/theme/fansivibe_typography.dart';

class OnboardingV2ContextScreen extends StatefulWidget {
  const OnboardingV2ContextScreen({this.pickImage, super.key});

  final Future<XFile?> Function()? pickImage;

  @override
  State<OnboardingV2ContextScreen> createState() =>
      _OnboardingV2ContextScreenState();
}

class _OnboardingV2ContextScreenState extends State<OnboardingV2ContextScreen> {
  final _picker = ImagePicker();
  _ContextStage _stage = _ContextStage.method;
  int? _questionIndex;
  Uint8List? _photoBytes;
  String? _photoError;

  List<OnboardingContextQuestion> _questions(
    OnboardingJourneyController controller,
  ) {
    final goal = controller.journey?.goal;
    return goal == null
        ? const []
        : OnboardingContextQuestions.forGoal(goal, controller.journey!.answers);
  }

  void _back(BuildContext context, OnboardingJourneyController controller) {
    if (_stage == _ContextStage.photoReview) {
      setState(() => _stage = _ContextStage.method);
      return;
    }
    if (_stage == _ContextStage.questions) {
      final questions = _questions(controller);
      final index = _questionIndex ?? 0;
      if (index > 0) {
        setState(() => _questionIndex = index - 1);
      } else {
        setState(() => _stage = _ContextStage.method);
      }
      if (questions.isEmpty) setState(() => _stage = _ContextStage.method);
      return;
    }
    if (_stage == _ContextStage.complete &&
        controller.journey?.answers['personalization_mode'] == 'manual') {
      final questions = _questions(controller);
      setState(() {
        _stage = _ContextStage.questions;
        _questionIndex = questions.isEmpty ? 0 : questions.length - 1;
      });
      return;
    }
    controller.navigateBackward();
    if (context.canPop()) {
      context.pop();
    } else {
      context.goNamed(RouteNames.onboarding2Assistance, extra: controller);
    }
  }

  Future<void> _pickPhoto() async {
    setState(() => _photoError = null);
    try {
      final file =
          await (widget.pickImage?.call() ??
              _picker.pickImage(
                source: ImageSource.gallery,
                requestFullMetadata: false,
              ));
      if (file == null) return;
      final bytes = await file.readAsBytes();
      if (!mounted) return;
      if (bytes.isEmpty) {
        setState(() => _photoError = 'That image could not be opened.');
        return;
      }
      setState(() {
        _photoBytes = bytes;
        _stage = _ContextStage.photoReview;
      });
    } catch (_) {
      if (mounted) {
        setState(
          () => _photoError = 'Photo selection is unavailable right now.',
        );
      }
    }
  }

  void _startManual(OnboardingJourneyController controller) {
    controller.updateAnswer('personalization_mode', 'manual');
    final questions = _questions(controller);
    final firstOpen = questions.indexWhere(
      (question) =>
          !controller.journey!.answers.containsKey(question.id) &&
          !controller.journey!.skippedQuestionIdentifiers.contains(question.id),
    );
    setState(() {
      _questionIndex = firstOpen < 0 ? questions.length : firstOpen;
      _stage = _ContextStage.questions;
    });
  }

  void _continueGenerally(OnboardingJourneyController controller) {
    controller.updateAnswer('personalization_mode', 'general');
    setState(() {
      _photoBytes = null;
      _stage = _ContextStage.complete;
    });
  }

  void _answer(
    OnboardingJourneyController controller,
    OnboardingContextQuestion question,
    String? answer,
  ) {
    if (answer == null) {
      controller.skipQuestion(question.id);
    } else {
      controller.updateAnswer(question.id, answer);
    }
    final goal = controller.journey?.goal;
    if (goal != null) {
      final answers = controller.journey!.answers;
      for (final dependent in OnboardingContextQuestions.forGoalIncludingHidden(
        goal,
      )) {
        if (!dependent.isVisible(answers) &&
            (answers.containsKey(dependent.id) ||
                controller.journey!.skippedQuestionIdentifiers.contains(
                  dependent.id,
                ))) {
          controller.updateAnswer(dependent.id, null);
        }
      }
    }

    final questions = _questions(controller);
    final next = (_questionIndex ?? 0) + 1;
    setState(() {
      _questionIndex = next;
      if (next >= questions.length) _stage = _ContextStage.complete;
    });
  }

  void _continueToResult(
    BuildContext context,
    OnboardingJourneyController controller,
  ) {
    context.goNamed(RouteNames.onboarding2Result, extra: controller);
  }

  @override
  Widget build(BuildContext context) {
    final controller = OnboardingJourneyScope.of(context);
    final journey = controller.journey;
    if (!controller.canResumeJourney ||
        journey?.goal == null ||
        journey?.assistance != OnboardingAssistance.guided) {
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (context.mounted) {
          context.goNamed(RouteNames.onboarding2Welcome);
        }
      });
    }

    final questions = _questions(controller);
    final index =
        _questionIndex ??
        questions.indexWhere(
          (question) =>
              !(journey?.answers.containsKey(question.id) ?? false) &&
              !(journey?.skippedQuestionIdentifiers.contains(question.id) ??
                  false),
        );
    final current = index >= 0 && index < questions.length
        ? questions[index]
        : null;
    final progress = switch (_stage) {
      _ContextStage.method => .55,
      _ContextStage.photoReview => .64,
      _ContextStage.questions =>
        questions.isEmpty ? .82 : .62 + .25 * ((index + 1) / questions.length),
      _ContextStage.complete => .90,
    };

    return OnboardingV2Page(
      padding: EdgeInsets.zero,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          OnboardingV2TopBar(
            progress: progress,
            onBack: () => _back(context, controller),
            onSkip: () {
              if (_stage == _ContextStage.questions && current != null) {
                _answer(controller, current, null);
              } else {
                _continueGenerally(controller);
              }
            },
          ),
          Padding(
            padding: const EdgeInsets.fromLTRB(
              FansivibeSpacing.lg,
              FansivibeSpacing.md,
              FansivibeSpacing.lg,
              FansivibeSpacing.lg,
            ),
            child: switch (_stage) {
              _ContextStage.method => _methodView(controller),
              _ContextStage.photoReview => _photoView(controller),
              _ContextStage.questions =>
                current == null
                    ? _completionView(context, controller)
                    : _questionView(
                        controller,
                        current,
                        index,
                        questions.length,
                      ),
              _ContextStage.complete => _completionView(context, controller),
            },
          ),
        ],
      ),
    );
  }

  Widget _methodView(OnboardingJourneyController controller) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      _heading(
        'Make it more relevant',
        'Choose how much information you want to share.',
      ),
      const SizedBox(height: FansivibeSpacing.md),
      _methodCard(
        'Add a photo',
        'Optional photo selection. It stays on this screen and is not analyzed.',
        Icons.photo_outlined,
        _pickPhoto,
      ),
      _methodCard(
        'Answer a few questions',
        'Share only the details that feel useful to you.',
        Icons.fact_check_outlined,
        () => _startManual(controller),
      ),
      _methodCard(
        'Continue generally',
        'Continue without sharing personal information.',
        Icons.explore_outlined,
        () => _continueGenerally(controller),
      ),
      if (_photoError != null) ...[
        const SizedBox(height: FansivibeSpacing.sm),
        Text(_photoError!, style: FansivibeTypography.bodyMediumWithFamily),
      ],
    ],
  );

  Widget _photoView(OnboardingJourneyController controller) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      _heading(
        'Your photo stays on this screen',
        'Photo-based guidance is not connected yet. The image will not be uploaded, analyzed or added to your journey checkpoint.',
      ),
      const SizedBox(height: FansivibeSpacing.md),
      if (_photoBytes case final bytes?)
        ClipRRect(
          borderRadius: BorderRadius.circular(16),
          child: ConstrainedBox(
            constraints: const BoxConstraints(maxHeight: 300),
            child: Image.memory(bytes, fit: BoxFit.contain),
          ),
        ),
      const SizedBox(height: FansivibeSpacing.md),
      FansiButton.primary(
        label: 'Answer questions instead',
        onPressed: () => _startManual(controller),
      ),
      const SizedBox(height: FansivibeSpacing.xs),
      FansiButton.secondary(
        label: 'Continue generally',
        onPressed: () => _continueGenerally(controller),
      ),
    ],
  );

  Widget _questionView(
    OnboardingJourneyController controller,
    OnboardingContextQuestion question,
    int index,
    int count,
  ) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      _heading(question.prompt, 'Choose what best describes your situation.'),
      const SizedBox(height: FansivibeSpacing.sm),
      Text(
        'Question ${index + 1} of $count · Optional',
        style: FansivibeTypography.bodyMediumWithFamily.copyWith(
          color: FansivibeColors.secondary,
        ),
      ),
      const SizedBox(height: FansivibeSpacing.md),
      for (final option in question.options) ...[
        Semantics(
          button: true,
          selected: controller.journey?.answers[question.id] == option.id,
          label: option.label,
          child: FansivibeCard(
            variant: controller.journey?.answers[question.id] == option.id
                ? CardVariant.high
                : CardVariant.container,
            padding: const EdgeInsets.all(FansivibeSpacing.md),
            margin: const EdgeInsets.only(bottom: FansivibeSpacing.xs),
            onTap: () => controller.updateAnswer(question.id, option.id),
            child: Row(
              children: [
                Expanded(
                  child: Text(
                    option.label,
                    style: FansivibeTypography.titleLargeWithFamily,
                  ),
                ),
                if (controller.journey?.answers[question.id] == option.id)
                  const Icon(Icons.check_circle_outline_rounded),
              ],
            ),
          ),
        ),
      ],
      const SizedBox(height: FansivibeSpacing.sm),
      FansiButton.primary(
        label: index + 1 == count ? 'Finish questions' : 'Continue',
        onPressed: () => _answer(
          controller,
          question,
          controller.journey?.answers[question.id],
        ),
      ),
      FansiButton.tertiary(
        label: 'Skip this question',
        onPressed: () => _answer(controller, question, null),
      ),
    ],
  );

  Widget _completionView(
    BuildContext context,
    OnboardingJourneyController controller,
  ) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      _heading(
        'Thanks for sharing',
        'Your answers stay in journey context. Next, choose the supported feature to open.',
      ),
      const SizedBox(height: FansivibeSpacing.md),
      FansiButton.primary(
        label: 'See your next step',
        icon: Icons.arrow_forward_rounded,
        onPressed: () => _continueToResult(context, controller),
      ),
      FansiButton.tertiary(
        label: 'Review answers',
        onPressed: () {
          final questions = _questions(controller);
          setState(() {
            _stage = _ContextStage.questions;
            _questionIndex = questions.isEmpty ? 0 : questions.length - 1;
          });
        },
      ),
    ],
  );

  Widget _heading(String title, String subtitle) => Column(
    crossAxisAlignment: CrossAxisAlignment.stretch,
    children: [
      Semantics(
        header: true,
        child: Text(title, style: FansivibeTypography.headlineMediumWithFamily),
      ),
      const SizedBox(height: FansivibeSpacing.xs),
      Text(subtitle, style: FansivibeTypography.bodyMediumWithFamily),
    ],
  );

  Widget _methodCard(
    String title,
    String description,
    IconData icon,
    VoidCallback onTap,
  ) => Semantics(
    button: true,
    label: '$title. $description',
    child: FansivibeCard(
      variant: CardVariant.container,
      padding: const EdgeInsets.all(FansivibeSpacing.md),
      margin: const EdgeInsets.only(bottom: FansivibeSpacing.sm),
      onTap: onTap,
      child: Row(
        children: [
          Icon(icon, color: FansivibeColors.primary),
          const SizedBox(width: FansivibeSpacing.md),
          Expanded(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(title, style: FansivibeTypography.titleLargeWithFamily),
                const SizedBox(height: FansivibeSpacing.xs),
                Text(
                  description,
                  style: FansivibeTypography.bodyMediumWithFamily,
                ),
              ],
            ),
          ),
          const Icon(Icons.chevron_right_rounded),
        ],
      ),
    ),
  );
}

enum _ContextStage { method, photoReview, questions, complete }
