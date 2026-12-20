import 'package:flutter/material.dart';

/// Primary, secondary and text actions share the Material focus and disabled styles.
class FansiButton extends StatelessWidget {
  const FansiButton.primary({
    required this.label,
    this.icon,
    this.onPressed,
    this.expanded = true,
    super.key,
  }) : variant = FansiButtonVariant.primary;

  const FansiButton.secondary({
    required this.label,
    this.icon,
    this.onPressed,
    this.expanded = true,
    super.key,
  }) : variant = FansiButtonVariant.secondary;

  const FansiButton.tertiary({required this.label, this.onPressed, super.key})
    : variant = FansiButtonVariant.tertiary,
      icon = null,
      expanded = false;

  final FansiButtonVariant variant;
  final String label;
  final IconData? icon;
  final VoidCallback? onPressed;
  final bool expanded;

  @override
  Widget build(BuildContext context) {
    final Widget button = switch (variant) {
      FansiButtonVariant.primary => _primary(context),
      FansiButtonVariant.secondary => _secondary(context),
      FansiButtonVariant.tertiary => _tertiary(context),
    };

    if (expanded) {
      return SizedBox(width: double.infinity, child: button);
    }
    return button;
  }

  Widget _primary(BuildContext context) => icon == null
      ? FilledButton(onPressed: onPressed, child: Text(label))
      : FilledButton.icon(
          onPressed: onPressed,
          icon: Icon(icon),
          label: Text(label),
        );

  Widget _secondary(BuildContext context) => icon == null
      ? OutlinedButton(onPressed: onPressed, child: Text(label))
      : OutlinedButton.icon(
          onPressed: onPressed,
          icon: Icon(icon),
          label: Text(label),
        );

  Widget _tertiary(BuildContext context) =>
      TextButton(onPressed: onPressed, child: Text(label));
}

enum FansiButtonVariant { primary, secondary, tertiary }
