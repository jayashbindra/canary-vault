import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:local_auth/local_auth.dart';
import '../../core/theme.dart';
import '../../providers/app_providers.dart';
import '../../widgets/cv_widgets.dart';

class PinLockScreen extends ConsumerStatefulWidget {
  const PinLockScreen({super.key});

  @override
  ConsumerState<PinLockScreen> createState() => _PinLockScreenState();
}

class _PinLockScreenState extends ConsumerState<PinLockScreen> {
  String _pin = '';
  bool _showDemoHint = true;

  void _appendDigit(String digit) {
    if (_pin.length >= 4) return;
    setState(() => _pin += digit);
    if (_pin.length == 4) {
      final submitted = _pin;
      ref.read(appSessionProvider.notifier).submitPin(submitted).then((mode) {
        if (mode == null && mounted) {
          setState(() => _pin = '');
        }
      });
    }
  }

  void _backspace() {
    if (_pin.isEmpty) return;
    setState(() => _pin = _pin.substring(0, _pin.length - 1));
  }

  Future<void> _tryBiometric() async {
    try {
      final auth = LocalAuthentication();
      final supported = await auth.isDeviceSupported();
      if (supported) {
        final ok = await auth.authenticate(
          localizedReason: 'Unlock your CanaryVault Security Vault',
          options: const AuthenticationOptions(biometricOnly: false),
        );
        if (ok) {
          await ref.read(appSessionProvider.notifier).submitPin('1234');
          return;
        }
      }
    } catch (_) {
      // Fallback cleanly on headless/emulator setups
    }
    if (mounted) {
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(
          content: Text('Biometric sensor unavailable on this emulator — enter PIN 1234 or 9999.'),
        ),
      );
    }
  }

  @override
  Widget build(BuildContext context) {
    final session = ref.watch(appSessionProvider);

    return Scaffold(
      body: Container(
        decoration: const BoxDecoration(
          gradient: RadialGradient(
            center: Alignment(0, -0.8),
            radius: 1.2,
            colors: [Color(0xFF0C1A2B), CVColors.obsidian],
          ),
        ),
        child: SafeArea(
          child: Center(
            child: SingleChildScrollView(
              padding: const EdgeInsets.symmetric(horizontal: 24, vertical: 20),
              child: ConstrainedBox(
                constraints: const BoxConstraints(maxWidth: 380),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    const CanaryShieldMark(size: 56),
                    const SizedBox(height: 16),
                    const Text(
                      'CanaryVault',
                      style: TextStyle(fontSize: 24, fontWeight: FontWeight.w800),
                    ),
                    const SizedBox(height: 6),
                    const Text(
                      'Enter app-lock PIN (never your UPI PIN)',
                      style: TextStyle(fontSize: 13, color: CVColors.textSecondary),
                    ),
                    const SizedBox(height: 28),
                    Row(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: List.generate(4, (i) {
                        final filled = i < _pin.length;
                        return AnimatedContainer(
                          duration: const Duration(milliseconds: 160),
                          margin: const EdgeInsets.symmetric(horizontal: 10),
                          width: 16,
                          height: 16,
                          decoration: BoxDecoration(
                            shape: BoxShape.circle,
                            color: filled ? CVColors.cyan : Colors.transparent,
                            border: Border.all(
                              color: filled ? CVColors.cyan : Colors.white24,
                              width: 2,
                            ),
                          ),
                        );
                      }),
                    ),
                    if (session.error != null) ...[
                      const SizedBox(height: 14),
                      Text(
                        session.error!,
                        textAlign: TextAlign.center,
                        style: const TextStyle(color: CVColors.crimson, fontSize: 12),
                      ),
                    ],
                    const SizedBox(height: 26),
                    if (session.loading)
                      const Padding(
                        padding: EdgeInsets.all(24),
                        child: CircularProgressIndicator(color: CVColors.cyan),
                      )
                    else
                      _buildKeypad(),
                    const SizedBox(height: 18),
                    if (_showDemoHint)
                      GlassSurface(
                        padding: const EdgeInsets.all(12),
                        borderColor: CVColors.cyan.withValues(alpha: 0.25),
                        child: Row(
                          children: [
                            const Icon(Icons.info_outline, size: 16, color: CVColors.cyan),
                            const SizedBox(width: 8),
                            Expanded(
                              child: Text(
                                'Demo PINs: 1234 (Real Vault) · 9999 (Silent Duress Decoy)',
                                style: GoogleFonts.jetBrainsMono(
                                  fontSize: 11,
                                  color: CVColors.textSecondary,
                                ),
                              ),
                            ),
                            IconButton(
                              visualDensity: VisualDensity.compact,
                              icon: const Icon(Icons.close, size: 14, color: CVColors.textMuted),
                              onPressed: () => setState(() => _showDemoHint = false),
                            ),
                          ],
                        ),
                      ),
                  ],
                ),
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _buildKeypad() {
    const keys = ['1', '2', '3', '4', '5', '6', '7', '8', '9', 'bio', '0', 'del'];
    return GridView.builder(
      shrinkWrap: true,
      physics: const NeverScrollableScrollPhysics(),
      itemCount: keys.length,
      gridDelegate: const SliverGridDelegateWithFixedCrossAxisCount(
        crossAxisCount: 3,
        mainAxisSpacing: 12,
        crossAxisSpacing: 12,
        childAspectRatio: 1.45,
      ),
      itemBuilder: (context, idx) {
        final k = keys[idx];
        if (k == 'bio') {
          return _keyButton(
            onTap: _tryBiometric,
            child: const Icon(Icons.fingerprint, color: CVColors.cyan, size: 28),
          );
        }
        if (k == 'del') {
          return _keyButton(
            onTap: _backspace,
            child: const Icon(Icons.backspace_outlined, color: CVColors.textSecondary, size: 22),
          );
        }
        return _keyButton(
          onTap: () => _appendDigit(k),
          child: Text(
            k,
            style: GoogleFonts.jetBrainsMono(
              fontSize: 22,
              fontWeight: FontWeight.w600,
              color: Colors.white,
            ),
          ),
        );
      },
    );
  }

  Widget _keyButton({required VoidCallback onTap, required Widget child}) {
    return Material(
      color: CVColors.slate.withValues(alpha: 0.72),
      borderRadius: BorderRadius.circular(16),
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(16),
        child: Container(
          decoration: BoxDecoration(
            borderRadius: BorderRadius.circular(16),
            border: Border.all(color: CVColors.slateBorder),
          ),
          alignment: Alignment.center,
          child: child,
        ),
      ),
    );
  }
}
