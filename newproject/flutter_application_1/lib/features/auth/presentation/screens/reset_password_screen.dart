import 'package:flutter/material.dart';
import 'package:go_router/go_router.dart';
import 'package:fansivibe/features/auth/data/auth_models.dart';
import 'package:fansivibe/features/auth/data/auth_repository.dart';

class ResetPasswordScreen extends StatefulWidget {
  const ResetPasswordScreen({required this.token, super.key, this.repository});

  final String token;
  final AuthRepository? repository;

  @override
  State<ResetPasswordScreen> createState() => _ResetPasswordScreenState();
}

class _ResetPasswordScreenState extends State<ResetPasswordScreen> {
  late final AuthRepository _repository =
      widget.repository ?? AuthRepositoryImpl();
  final _password = TextEditingController();
  final _confirm = TextEditingController();
  bool _working = false;
  String? _error;

  @override
  void dispose() {
    _password.dispose();
    _confirm.dispose();
    super.dispose();
  }

  Future<void> _submit() async {
    if (_password.text != _confirm.text || _password.text.length < 8) {
      setState(
        () => _error = 'Use matching passwords with at least 8 characters.',
      );
      return;
    }
    setState(() {
      _working = true;
      _error = null;
    });
    final result = await _repository.resetPassword(
      token: widget.token,
      password: _password.text,
    );
    if (!mounted) return;
    setState(() => _working = false);
    if (result == AuthStatus.passwordReset) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Password updated. Sign in with your new password.'),
        ),
      );
      context.go('/sign-in');
    } else {
      setState(
        () => _error = result == AuthStatus.invalidInput
            ? 'Password must contain at least 8 characters, including a letter and a number.'
            : 'This reset link is invalid or expired. Request a new one.',
      );
    }
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Reset password')),
    body: SafeArea(
      child: Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            const Text('Choose a new password'),
            const SizedBox(height: 20),
            TextField(
              controller: _password,
              obscureText: true,
              decoration: const InputDecoration(labelText: 'New password'),
            ),
            TextField(
              controller: _confirm,
              obscureText: true,
              decoration: const InputDecoration(labelText: 'Confirm password'),
            ),
            if (_error != null)
              Padding(
                padding: const EdgeInsets.only(top: 12),
                child: Text(
                  _error!,
                  style: TextStyle(color: Theme.of(context).colorScheme.error),
                ),
              ),
            const SizedBox(height: 20),
            FilledButton(
              onPressed: _working ? null : _submit,
              child: Text(_working ? 'Updating…' : 'Update password'),
            ),
          ],
        ),
      ),
    ),
  );
}
