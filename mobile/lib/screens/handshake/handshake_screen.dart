import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:google_fonts/google_fonts.dart';
import '../../core/theme.dart';
import '../../providers/app_providers.dart';
import '../../widgets/cv_widgets.dart';

class HandshakeScreen extends ConsumerWidget {
  const HandshakeScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final session = ref.watch(appSessionProvider);
    final hs = session.activeHandshake;
    final rem = session.handshakeSeconds;

    return RefreshIndicator(
      color: CVColors.cyan,
      onRefresh: () => ref.read(appSessionProvider.notifier).refreshAll(),
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 16, 18, 108),
        children: [
          const Text(
            'Mutual Bank Handshake',
            style: TextStyle(fontSize: 22, fontWeight: FontWeight.w800),
          ),
          const SizedBox(height: 4),
          const Text(
            'Real bank agents push a 30-second rotating code here before asking you anything.',
            style: TextStyle(fontSize: 13, color: CVColors.textSecondary),
          ),
          const SizedBox(height: 24),
          if (hs != null && rem > 0) ...[
            GlassSurface(
              padding: const EdgeInsets.symmetric(vertical: 28, horizontal: 20),
              borderColor: CVColors.cyan.withValues(alpha: 0.45),
              child: Column(
                children: [
                  const StatusPill(label: 'VERIFIED INCOMING CALL', color: CVColors.cyan),
                  const SizedBox(height: 20),
                  HandshakeCountdownRing(
                    secondsRemaining: rem,
                    code: hs.currentCode,
                  ),
                  const SizedBox(height: 20),
                  Text(
                    hs.bankName,
                    style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    '${hs.agentName} · ${hs.agentId}',
                    style: GoogleFonts.jetBrainsMono(
                      fontSize: 13,
                      color: CVColors.cyan,
                    ),
                  ),
                  const SizedBox(height: 4),
                  Text(
                    '${hs.department} — ${hs.reason}',
                    textAlign: TextAlign.center,
                    style: const TextStyle(fontSize: 12, color: CVColors.textSecondary),
                  ),
                  const SizedBox(height: 20),
                  SizedBox(
                    width: double.infinity,
                    child: FilledButton.icon(
                      style: FilledButton.styleFrom(
                        backgroundColor: CVColors.emerald,
                        foregroundColor: CVColors.obsidian,
                        padding: const EdgeInsets.symmetric(vertical: 14),
                      ),
                      onPressed: () async {
                        await ref.read(appSessionProvider.notifier).confirmActiveHandshake();
                        if (context.mounted) {
                          ScaffoldMessenger.of(context).showSnackBar(
                            const SnackBar(content: Text('Bank call verified & logged!')),
                          );
                        }
                      },
                      icon: const Icon(Icons.verified_user_rounded),
                      label: const Text(
                        'Code Matches — Confirm Call',
                        style: TextStyle(fontWeight: FontWeight.w700),
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ] else ...[
            GlassSurface(
              padding: const EdgeInsets.all(24),
              borderColor: CVColors.amber.withValues(alpha: 0.45),
              fillColor: CVColors.amber.withValues(alpha: 0.08),
              child: const Column(
                children: [
                  Icon(Icons.phone_disabled_rounded, size: 48, color: CVColors.amber),
                  SizedBox(height: 16),
                  Text(
                    'No active bank call verified',
                    style: TextStyle(fontSize: 18, fontWeight: FontWeight.w700),
                    textAlign: TextAlign.center,
                  ),
                  SizedBox(height: 10),
                  Text(
                    'If someone claims to be from your bank right now, hang up immediately! Legitimate agents must trigger a live 6-digit Mutual Handshake code here.',
                    textAlign: TextAlign.center,
                    style: TextStyle(fontSize: 13, color: CVColors.textSecondary, height: 1.45),
                  ),
                ],
              ),
            ),
          ],
          const SizedBox(height: 16),
          OutlinedButton.icon(
            onPressed: () => ref.read(appSessionProvider.notifier).refreshAll(),
            icon: const Icon(Icons.sync),
            label: const Text('Poll Server Now'),
          ),
        ],
      ),
    );
  }
}
