import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:google_fonts/google_fonts.dart';
import '../../core/theme.dart';
import '../../providers/app_providers.dart';
import '../../widgets/cv_widgets.dart';
import '../drills/scam_drills_screen.dart';
import '../emergency/emergency_pack_screen.dart';

class HomeScreen extends ConsumerWidget {
  const HomeScreen({super.key, required this.onNavigateTab});
  final ValueChanged<int> onNavigateTab;

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final session = ref.watch(appSessionProvider);
    final ov = session.overview;
    final score = ov?.safetyScore ?? session.user?.safetyScore ?? 90;
    final activeHs = session.activeHandshake;

    return RefreshIndicator(
      color: CVColors.cyan,
      onRefresh: () => ref.read(appSessionProvider.notifier).refreshAll(),
      child: ListView(
        padding: const EdgeInsets.fromLTRB(18, 12, 18, 108),
        children: [
          Row(
            children: [
              const CanaryShieldMark(size: 36),
              const SizedBox(width: 10),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      session.user?.fullName ?? 'Aarav Sharma',
                      style: const TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
                    ),
                    Text(
                      session.user?.bankCustomerId ?? 'CV-HDFC-10482',
                      style: GoogleFonts.jetBrainsMono(
                        fontSize: 11,
                        color: CVColors.textSecondary,
                      ),
                    ),
                  ],
                ),
              ),
              IconButton(
                tooltip: 'Lock Vault',
                icon: const Icon(Icons.lock_outline, color: CVColors.textSecondary),
                onPressed: () => ref.read(appSessionProvider.notifier).lockApp(),
              ),
            ],
          ),
          const SizedBox(height: 18),

          if (session.latestLeakBanner != null) ...[
            GlassSurface(
              borderColor: CVColors.crimson.withValues(alpha: 0.6),
              fillColor: CVColors.crimson.withValues(alpha: 0.14),
              child: Row(
                children: [
                  const Icon(Icons.warning_amber_rounded, color: CVColors.crimson),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      session.latestLeakBanner!,
                      style: const TextStyle(
                        color: Colors.white,
                        fontSize: 12,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ),
                  TextButton(
                    onPressed: () => onNavigateTab(3),
                    child: const Text('KILL', style: TextStyle(color: CVColors.crimson)),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 14),
          ],

          GlassSurface(
            padding: const EdgeInsets.symmetric(vertical: 22, horizontal: 16),
            child: Column(
              children: [
                SafetyScoreRing(score: score),
                const SizedBox(height: 12),
                Text(
                  score >= 75
                      ? 'Strong Protection Active'
                      : 'Action Needed — Review Leak Alert',
                  style: TextStyle(
                    fontWeight: FontWeight.w600,
                    color: score >= 75 ? CVColors.emerald : CVColors.amber,
                  ),
                ),
                const SizedBox(height: 14),
                SizedBox(
                  width: double.infinity,
                  child: FilledButton.icon(
                    style: FilledButton.styleFrom(
                      backgroundColor: CVColors.cyan,
                      foregroundColor: CVColors.obsidian,
                      padding: const EdgeInsets.symmetric(vertical: 14),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(14)),
                    ),
                    onPressed: () => onNavigateTab(1),
                    icon: const Icon(Icons.phone_in_talk_rounded),
                    label: Text(
                      activeHs != null
                          ? 'Verify Live Call (${activeHs.currentCode})'
                          : 'Verify Bank Call',
                      style: const TextStyle(fontWeight: FontWeight.w700),
                    ),
                  ),
                ),
              ],
            ),
          ),

          const SizedBox(height: 16),
          Row(
            children: [
              Expanded(
                child: _statTile(
                  'Active Aliases',
                  '${ov?.activeAliases ?? session.aliases.length}',
                  CVColors.emerald,
                  () => onNavigateTab(3),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: _statTile(
                  'Recent Checks',
                  '${ov?.totalScamChecks ?? 3}',
                  CVColors.cyan,
                  () => onNavigateTab(2),
                ),
              ),
            ],
          ),
          const SizedBox(height: 12),
          Row(
            children: [
              Expanded(
                child: _actionTile(
                  icon: Icons.quiz_outlined,
                  color: CVColors.indigo,
                  title: '60s Scam Drills',
                  subtitle: '${ov?.xpPoints ?? 420} XP · ${ov?.streakDays ?? 5}d streak',
                  onTap: () => Navigator.push(
                    context,
                    MaterialPageRoute(builder: (_) => const ScamDrillsScreen()),
                  ),
                ),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: _actionTile(
                  icon: Icons.emergency_outlined,
                  color: CVColors.crimson,
                  title: '1930 Emergency',
                  subtitle: 'Freeze & Evidence Pack',
                  onTap: () => Navigator.push(
                    context,
                    MaterialPageRoute(builder: (_) => const EmergencyPackScreen()),
                  ),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _statTile(String label, String value, Color color, VoidCallback onTap) {
    return GestureDetector(
      onTap: onTap,
      child: GlassSurface(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(label, style: const TextStyle(fontSize: 12, color: CVColors.textSecondary)),
            const SizedBox(height: 6),
            Text(
              value,
              style: GoogleFonts.jetBrainsMono(
                fontSize: 28,
                fontWeight: FontWeight.w700,
                color: color,
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _actionTile({
    required IconData icon,
    required Color color,
    required String title,
    required String subtitle,
    required VoidCallback onTap,
  }) {
    return GestureDetector(
      onTap: onTap,
      child: GlassSurface(
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(icon, color: color, size: 22),
            const SizedBox(height: 10),
            Text(title, style: const TextStyle(fontSize: 14, fontWeight: FontWeight.w700)),
            const SizedBox(height: 2),
            Text(subtitle, style: const TextStyle(fontSize: 11, color: CVColors.textSecondary)),
          ],
        ),
      ),
    );
  }
}
