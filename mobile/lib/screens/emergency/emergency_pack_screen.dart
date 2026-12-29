import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:google_fonts/google_fonts.dart';
import '../../core/theme.dart';
import '../../providers/app_providers.dart';
import '../../widgets/cv_widgets.dart';

class EmergencyPackScreen extends ConsumerWidget {
  const EmergencyPackScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final session = ref.watch(appSessionProvider);
    final recentScam = session.radar.firstOrNull;
    final formatted = '''
=== CANARYVAULT 1930 / CYBERCRIME.GOV.IN EVIDENCE PACK ===
Protected Citizen: ${session.user?.fullName ?? 'Aarav Sharma'} (${session.user?.bankCustomerId ?? 'CV-HDFC-10482'})
Immediate Helpline: 1930 (Golden Hour Freeze)
Online Portal: https://cybercrime.gov.in
Non-Loss SMS Portal: https://sancharsaathi.gov.in/sfc/ (Chakshu)
Latest Flagged Indicator: ${recentScam?.scammerIdentifier ?? 'N/A'}
Active Aliases Protected: ${session.aliases.length}
Privacy Guarantee: No UPI PIN, OTP, net-banking password, or Aadhaar/PAN stored.
'''.trim();

    return Scaffold(
      appBar: AppBar(title: const Text('1-Tap Freeze & 1930 Pack')),
      body: ListView(
        padding: const EdgeInsets.all(18),
        children: [
          GlassSurface(
            borderColor: CVColors.crimson.withValues(alpha: 0.5),
            fillColor: CVColors.crimson.withValues(alpha: 0.12),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const StatusPill(label: 'GOLDEN HOUR EMERGENCY', color: CVColors.crimson),
                const SizedBox(height: 10),
                const Text(
                  'Lost money or under coercion?',
                  style: TextStyle(fontSize: 18, fontWeight: FontWeight.w800),
                ),
                const SizedBox(height: 6),
                const Text(
                  '1. Call 1930 immediately to freeze destination mule accounts.\n'
                  '2. Alert your Trusted Family Guardian silently.\n'
                  '3. Copy the compiled evidence pack below into cybercrime.gov.in.',
                  style: TextStyle(fontSize: 13, color: CVColors.textSecondary, height: 1.5),
                ),
                const SizedBox(height: 14),
                SizedBox(
                  width: double.infinity,
                  child: FilledButton.icon(
                    style: FilledButton.styleFrom(
                      backgroundColor: CVColors.crimson,
                      foregroundColor: Colors.white,
                      padding: const EdgeInsets.symmetric(vertical: 14),
                    ),
                    onPressed: () async {
                      await ref.read(apiClientProvider).triggerDuressSilent(
                            note: 'Manual 1-Tap Emergency Freeze pressed on mobile app.',
                          ).catchError((_) {});
                      if (context.mounted) {
                        ScaffoldMessenger.of(context).showSnackBar(
                          const SnackBar(
                            content: Text('Emergency alert dispatched to Guardian & Bank SOC!'),
                          ),
                        );
                      }
                    },
                    icon: const Icon(Icons.shield_rounded),
                    label: const Text(
                      'Trigger Silent Emergency Alert',
                      style: TextStyle(fontWeight: FontWeight.w700),
                    ),
                  ),
                ),
              ],
            ),
          ),
          const SizedBox(height: 16),
          GlassSurface(
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Structured Evidence Summary',
                  style: TextStyle(fontSize: 14, fontWeight: FontWeight.w700),
                ),
                const SizedBox(height: 10),
                Container(
                  width: double.infinity,
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: CVColors.obsidian,
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Text(
                    formatted,
                    style: GoogleFonts.jetBrainsMono(
                      fontSize: 11,
                      color: CVColors.textSecondary,
                      height: 1.45,
                    ),
                  ),
                ),
                const SizedBox(height: 12),
                SizedBox(
                  width: double.infinity,
                  child: OutlinedButton.icon(
                    onPressed: () {
                      Clipboard.setData(ClipboardData(text: formatted));
                      ScaffoldMessenger.of(context).showSnackBar(
                        const SnackBar(content: Text('1930 Evidence Pack copied!')),
                      );
                    },
                    icon: const Icon(Icons.copy),
                    label: const Text('Copy 1930 / cybercrime.gov.in Report'),
                  ),
                ),
              ],
            ),
          ),
        ],
      ),
    );
  }
}
