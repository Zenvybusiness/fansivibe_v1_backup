import 'package:fansivibe/features/outfit_scan/data/outfit_scan_client.dart';
import 'package:fansivibe/features/profile/data/measurement_units.dart';
import 'package:fansivibe/features/profile/data/user_profile_models.dart';
import 'package:fansivibe/features/profile/data/user_profile_repository.dart';
import 'package:fansivibe/shared/auth/auth_session.dart';
import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'body_appearance_dialog.dart';

class SkinBodyEditor extends StatefulWidget {
  const SkinBodyEditor({
    super.key,
    required this.profile,
    required this.repository,
    this.bodyClient,
    this.pickBodyPhoto,
    this.photoCollectionAvailable = false,
  });

  final UserProfile profile;
  final UserProfileRepository repository;
  final OutfitScanClient? bodyClient;
  final Future<XFile?> Function()? pickBodyPhoto;
  final bool photoCollectionAvailable;

  @override
  State<SkinBodyEditor> createState() => _SkinBodyEditorState();
}

class _SkinBodyEditorState extends State<SkinBodyEditor> {
  static const _measurements = {
    'heightCm': ('Height', 'Standing height without shoes.'),
    'shoulderWidthCm': ('Shoulder width', 'Between the outer shoulder points.'),
    'chestCircumferenceCm': (
      'Chest circumference',
      'Around the fullest chest area.',
    ),
    'waistCircumferenceCm': (
      'Waist circumference',
      'Around the natural waist.',
    ),
    'hipCircumferenceCm': ('Hip circumference', 'Around the fullest hip area.'),
    'neckCircumferenceCm': (
      'Neck circumference',
      'Around the base of the neck.',
    ),
    'upperArmCircumferenceCm': (
      'Upper arm circumference',
      'Around the fullest upper arm.',
    ),
    'thighCircumferenceCm': (
      'Thigh circumference',
      'Around the fullest thigh.',
    ),
    'inseamCm': ('Inseam', 'From the crotch seam to the desired trouser hem.'),
    'armLengthCm': ('Arm length', 'From the shoulder point to the wrist.'),
    'torsoLengthCm': (
      'Torso length',
      'From the base of the neck to the natural waist.',
    ),
    'footLengthCm': (
      'Foot length',
      'From the back of the heel to the longest toe.',
    ),
  };
  static const _skinDetails = {
    'skinSurfaceAppearance': (
      'Skin surface appearance',
      'Choose how your skin usually looks today; this is not a medical assessment.',
    ),
    'skinVisibleTexture': (
      'Visible skin texture',
      'Choose the closest description of visible texture, if any.',
    ),
    'skinToneEvenness': (
      'Skin tone evenness',
      'Choose whether your visible tone looks mostly consistent or varied.',
    ),
  };
  static const _proportionDetails = {
    'torsoLegProportion': (
      'Torso and leg proportion',
      'Choose the closest visible balance for clothing fit.',
    ),
    'shoulderSlope': (
      'Shoulder slope',
      'Choose the closest visible shoulder line.',
    ),
    'usualPostureAppearance': (
      'Usual posture appearance',
      'Choose how you usually stand or hold your shoulders; this is not a health assessment.',
    ),
  };
  final _form = GlobalKey<FormState>();
  final _session = AuthSession.authVersion.value;
  final _controllers = {
    for (final key in _measurements.keys) key: TextEditingController(),
  };
  late UserProfile _profile;
  String? _undertone;
  String? _shape;
  Map<String, String?> _skinValues = {};
  Map<String, String?> _proportionValues = {};
  Map<String, String> _fits = {};
  Map<(String, String, String), _Size> _sizes = {};
  bool _saving = false;
  bool _invalidated = false;
  bool _useInches = false;
  String? _message;

  @override
  void initState() {
    super.initState();
    _hydrate(widget.profile);
    AuthSession.authVersion.addListener(_invalidate);
  }

  @override
  void dispose() {
    AuthSession.authVersion.removeListener(_invalidate);
    for (final controller in _controllers.values) {
      controller.dispose();
    }
    super.dispose();
  }

  void _invalidate() => setState(() => _invalidated = true);

  Map<String, String> _fitsFrom(UserProfile profile) {
    final raw = profile.preferences['preferredFitsByCategory'];
    return {
      if (raw is Map)
        for (final entry in raw.entries)
          if (entry.key is String && entry.value is String)
            entry.key as String: entry.value as String,
    };
  }

  Map<(String, String, String), _Size> _sizesFrom(UserProfile profile) {
    final raw = profile.preferences['clothingSizes'];
    return {
      if (raw is List)
        for (final row in raw)
          if (_Size.fromJson(row) case final size?) size.key: size,
    };
  }

  void _hydrate(UserProfile profile) {
    _profile = profile;
    _undertone =
        profile.styleProfile.appearanceValue('skinUndertone') as String?;
    _shape = profile.styleProfile.appearanceValue('bodyShape') as String?;
    _skinValues = {
      for (final key in _skinDetails.keys)
        key: profile.styleProfile.appearanceValue(key) as String?,
    };
    _proportionValues = {
      for (final key in _proportionDetails.keys)
        key: profile.styleProfile.appearanceValue(key) as String?,
    };
    for (final entry in _controllers.entries) {
      entry.value.text =
          profile.styleProfile.appearanceValue(entry.key)?.toString() ?? '';
    }
    _fits = _fitsFrom(profile);
    _sizes = _sizesFrom(profile);
  }

  Map<String, String> _options(String key) =>
      _profile.currentAppearanceOptions[key] ?? const {};

  Future<void> _editSize([_Size? original]) async {
    final result = await showDialog<_Size>(
      context: context,
      builder: (_) => _SizeDialog(
        original: original,
        categories: _options('garmentCategories'),
        systems: _options('sizeSystems'),
        alphaSizes: _options('alphaSizes'),
      ),
    );
    if (!mounted || _invalidated || result == null) return;
    if (original == null && _sizes.containsKey(result.key)) {
      setState(
        () => _message =
            'That size context already exists. Edit its saved label instead.',
      );
      return;
    }
    setState(() {
      _sizes[result.key] = result;
      _message = null;
    });
  }

  void _toggleUnits() {
    setState(() {
      _useInches = !_useInches;
      for (final controller in _controllers.values) {
        final value = double.tryParse(controller.text.trim());
        if (value == null) continue;
        final converted = _useInches
            ? cmToInches(value)
            : inchesToCm(value);
        controller.text = converted.toStringAsFixed(1);
      }
    });
  }

  Future<void> _save() async {
    if (_saving || _invalidated || !(_form.currentState?.validate() ?? false)) {
      return;
    }
    final values = <String, Object?>{
      'skinUndertone': _undertone,
      'bodyShape': _shape,
      ..._skinValues,
      ..._proportionValues,
      for (final entry in _controllers.entries)
        entry.key: parseMeasurementToCm(
          entry.value.text,
          useInches: _useInches,
        ),
    };
    final patch = <String, dynamic>{
      for (final entry in values.entries)
        if (entry.value != _profile.styleProfile.appearanceValue(entry.key))
          entry.key: entry.value,
    };
    final beforeSizes = _sizesFrom(_profile);
    final sizeEdits = [
      for (final entry in _sizes.entries)
        if (beforeSizes[entry.key]?.label != entry.value.label)
          entry.value.toJson(),
      for (final entry in beforeSizes.entries)
        if (!_sizes.containsKey(entry.key)) entry.value.toJson(clear: true),
    ];
    final beforeFits = _fitsFrom(_profile);
    final fitEdits = {
      for (final category in {...beforeFits.keys, ..._fits.keys})
        if (beforeFits[category] != _fits[category]) category: _fits[category],
    };
    if (sizeEdits.isNotEmpty) patch['clothingSizes'] = sizeEdits;
    if (fitEdits.isNotEmpty) patch['preferredFits'] = fitEdits;
    if (patch.isEmpty) return;
    setState(() {
      _saving = true;
      _message = null;
    });
    UserProfile? accepted;
    try {
      accepted = await widget.repository.updateStyleAttributes({
        ...patch,
        'expectedVersion': _profile.version,
      });
    } catch (_) {
      // Retain the draft after a failed request.
    }
    if (!mounted || _session != AuthSession.authVersion.value) return;
    setState(() {
      _saving = false;
      if (accepted != null) _hydrate(accepted);
      _message = accepted == null
          ? 'Could not save. Try again, or reopen the editor to reload your profile.'
          : 'Skin and body details saved.';
    });
  }

  Widget _heading(String text) => Padding(
    padding: const EdgeInsets.only(top: 12, bottom: 8),
    child: Text(text, style: Theme.of(context).textTheme.titleMedium),
  );

  @override
  Widget build(BuildContext context) => AlertDialog(
    title: const Text('Skin and body details'),
    content: _invalidated
        ? const Text('Your account changed. Close this editor.')
        : SizedBox(
            width: 460,
            child: Form(
              key: _form,
              child: SingleChildScrollView(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    _heading('Skin'),
                    _selector(
                      label: 'Skin undertone',
                      value: _undertone,
                      guidance:
                          'Warm can look golden or peach, cool can look pink or rosy, and neutral can look balanced. Leave unset if unsure.',
                      options: _options('skinUndertone'),
                      onChanged: _saving
                          ? null
                          : (value) => setState(() => _undertone = value),
                    ),
                    _heading('Skin appearance'),
                    for (final entry in _skinDetails.entries)
                      _selector(
                        label: entry.value.$1,
                        value: _skinValues[entry.key],
                        guidance: entry.value.$2,
                        options: _options(entry.key),
                        onChanged: _saving
                            ? null
                            : (value) => setState(
                                () => _skinValues[entry.key] = value,
                              ),
                      ),
                    _heading('Body'),
                    if (AuthSession.isAuthenticated)
                      OutlinedButton(
                        onPressed: _saving
                            ? null
                            : () async {
                                final repository = widget.repository;
                                final saved = await showDialog<bool>(
                                  context: context,
                                  builder: (_) => BodyAppearanceDialog(
                                    client: widget.bodyClient,
                                    pickPhoto: widget.pickBodyPhoto,
                                    photoCollectionAvailable:
                                        widget.photoCollectionAvailable,
                                    repository:
                                        repository is UserProfileRepositoryImpl
                                        ? repository
                                        : null,
                                  ),
                                );
                                if (saved != true ||
                                    !mounted ||
                                    _session != AuthSession.authVersion.value) {
                                  return;
                                }
                                final refreshed = await widget.repository
                                    .fetchProfile(forceRefresh: true);
                                if (!mounted ||
                                    _session != AuthSession.authVersion.value ||
                                    refreshed == null) {
                                  return;
                                }
                                setState(() => _hydrate(refreshed));
                              },
                        child: const Text('Analyze body appearance'),
                      ),
                    _selector(
                      label: 'Body silhouette',
                      value: _shape,
                      guidance:
                          'Rectangle: similar shoulder and hip widths. Triangle: wider hips. Inverted triangle: wider shoulders. Hourglass: more defined waist. Oval: rounder midsection.',
                      options: _options('bodyShape'),
                      onChanged: _saving
                          ? null
                          : (value) => setState(() => _shape = value),
                    ),
                    Align(
                      alignment: Alignment.centerRight,
                      child: TextButton.icon(
                        onPressed: _saving ? null : _toggleUnits,
                        icon: const Icon(Icons.straighten_rounded, size: 18),
                        label: Text(
                          _useInches
                              ? 'Units: inches (in)'
                              : 'Units: centimetres (cm)',
                        ),
                      ),
                    ),
                    for (final entry in _measurements.entries)
                      Padding(
                        padding: const EdgeInsets.symmetric(vertical: 8),
                        child: TextFormField(
                          key: ValueKey(entry.key),
                          controller: _controllers[entry.key],
                          readOnly: _saving,
                          keyboardType: const TextInputType.numberWithOptions(
                            decimal: true,
                          ),
                          decoration: InputDecoration(
                            labelText:
                                '${entry.value.$1} (${_useInches ? 'in' : 'cm'})',
                            helperText: entry.value.$2,
                            border: const OutlineInputBorder(),
                          ),
                          validator: (text) {
                            final raw = text?.trim() ?? '';
                            if (raw.isEmpty) return null;
                            return parseMeasurementToCm(
                                      raw,
                                      useInches: _useInches,
                                    ) !=
                                    null
                                ? null
                                : 'Enter a positive number in ${_useInches ? 'inches' : 'cm'} or leave blank.';
                          },
                        ),
                      ),
                    _heading('Body proportions and posture'),
                    for (final entry in _proportionDetails.entries)
                      _selector(
                        label: entry.value.$1,
                        value: _proportionValues[entry.key],
                        guidance: entry.value.$2,
                        options: _options(entry.key),
                        onChanged: _saving
                            ? null
                            : (value) => setState(
                                () => _proportionValues[entry.key] = value,
                              ),
                      ),
                    _heading('Clothing sizes'),
                    for (final size in _sizes.values)
                      ListTile(
                        title: Text(
                          '${size.category} · ${size.system.toUpperCase()} ${size.label}',
                        ),
                        subtitle: size.brand == null ? null : Text(size.brand!),
                        onTap: _saving ? null : () => _editSize(size),
                        trailing: IconButton(
                          tooltip: 'Clear size',
                          icon: const Icon(Icons.close),
                          onPressed: _saving
                              ? null
                              : () => setState(() => _sizes.remove(size.key)),
                        ),
                      ),
                    TextButton(
                      onPressed: _saving ? null : () => _editSize(),
                      child: const Text('Add clothing size'),
                    ),
                    _heading('Preferred fit by category'),
                    for (final category in _options(
                      'garmentCategories',
                    ).entries)
                      Padding(
                        padding: const EdgeInsets.symmetric(vertical: 6),
                        child: _selector(
                          label: category.value,
                          value: _fits[category.key],
                          options: _options('fitOptions'),
                          onChanged: _saving
                              ? null
                              : (value) => setState(() {
                                  if (value == null) {
                                    _fits.remove(category.key);
                                  } else {
                                    _fits[category.key] = value;
                                  }
                                }),
                        ),
                      ),
                  ],
                ),
              ),
            ),
          ),
    actions: [
      if (!_invalidated && _message != null)
        Semantics(liveRegion: true, child: Text(_message!)),
      TextButton(
        onPressed: () => Navigator.pop(context),
        child: const Text('Close'),
      ),
      if (!_invalidated)
        FilledButton(
          onPressed: _saving ? null : _save,
          child: Text(_saving ? 'Saving…' : 'Save'),
        ),
    ],
  );
}

Widget _selector({
  required String label,
  required String? value,
  required Map<String, String> options,
  required ValueChanged<String?>? onChanged,
  String? guidance,
}) => DropdownButtonFormField<String>(
  key: ValueKey((label, value)),
  initialValue: value ?? '',
  isExpanded: true,
  decoration: InputDecoration(
    labelText: label,
    helperText: guidance,
    helperMaxLines: 5,
    border: const OutlineInputBorder(),
  ),
  items: [
    const DropdownMenuItem(value: '', child: Text('Not set')),
    for (final option in {
      ...options,
      if (value != null && !options.containsKey(value)) value: value,
    }.entries)
      DropdownMenuItem(value: option.key, child: Text(option.value)),
  ],
  onChanged: onChanged == null
      ? null
      : (choice) => onChanged(choice == '' ? null : choice),
);

class _Size {
  const _Size(this.category, this.system, this.label, this.brand);
  final String category;
  final String system;
  final String label;
  final String? brand;
  (String, String, String) get key =>
      (category, system, brand?.toLowerCase() ?? '');

  static _Size? fromJson(Object? raw) {
    if (raw case {
      'category': final String category,
      'sizeSystem': final String system,
      'sizeLabel': final String label,
      'brand': final String? brand,
    }) {
      return _Size(category, system, label, brand);
    }
    return null;
  }

  Map<String, Object?> toJson({bool clear = false}) => {
    'category': category,
    'sizeSystem': system,
    'sizeLabel': clear ? null : label,
    'brand': brand,
  };
}

class _SizeDialog extends StatefulWidget {
  const _SizeDialog({
    this.original,
    required this.categories,
    required this.systems,
    required this.alphaSizes,
  });
  final _Size? original;
  final Map<String, String> categories;
  final Map<String, String> systems;
  final Map<String, String> alphaSizes;
  @override
  State<_SizeDialog> createState() => _SizeDialogState();
}

class _SizeDialogState extends State<_SizeDialog> {
  final _form = GlobalKey<FormState>();
  late String? _category = widget.original?.category;
  late String? _system = widget.original?.system;
  late String? _alpha = widget.original?.label;
  late final _label = TextEditingController(text: widget.original?.label);
  late final _brand = TextEditingController(text: widget.original?.brand);
  String? _error;

  @override
  void dispose() {
    _label.dispose();
    _brand.dispose();
    super.dispose();
  }

  void _apply() {
    if (_category == null ||
        _system == null ||
        (_system == 'alpha' && _alpha == null)) {
      setState(() => _error = 'Choose a category, size system and size label.');
      return;
    }
    if (!(_form.currentState?.validate() ?? false)) return;
    final brand = _brand.text.trim().split(RegExp(r'\s+')).join(' ');
    Navigator.pop(
      context,
      _Size(
        _category!,
        _system!,
        _system == 'alpha' ? _alpha! : _label.text.trim(),
        brand.isEmpty ? null : brand,
      ),
    );
  }

  @override
  Widget build(BuildContext context) => AlertDialog(
    title: const Text('Clothing size'),
    scrollable: true,
    content: Form(
      key: _form,
      child: Column(
        mainAxisSize: MainAxisSize.min,
        children: [
          _selector(
            label: 'Garment category',
            value: _category,
            options: widget.categories,
            onChanged: widget.original != null
                ? null
                : (value) => setState(() => _category = value),
          ),
          _selector(
            label: 'Size system',
            value: _system,
            options: widget.systems,
            onChanged: widget.original != null
                ? null
                : (value) => setState(() {
                    _system = value;
                    _alpha = null;
                  }),
          ),
          if (_system == 'alpha')
            _selector(
              label: 'Size label',
              value: _alpha,
              options: widget.alphaSizes,
              onChanged: (value) => setState(() => _alpha = value),
            )
          else if (_system != null)
            TextFormField(
              controller: _label,
              maxLength: 40,
              decoration: const InputDecoration(labelText: 'Size label'),
              validator: (text) =>
                  RegExp(r'^[0-9]+(?:\.[0-9]+)?$').hasMatch(text?.trim() ?? '')
                  ? null
                  : 'Enter the number shown on the size label.',
            ),
          TextFormField(
            controller: _brand,
            maxLength: 100,
            readOnly: widget.original != null,
            decoration: const InputDecoration(labelText: 'Brand (optional)'),
          ),
          if (_error != null) Text(_error!),
        ],
      ),
    ),
    actions: [
      TextButton(
        onPressed: () => Navigator.pop(context),
        child: const Text('Cancel'),
      ),
      FilledButton(onPressed: _apply, child: const Text('Apply size')),
    ],
  );
}
