import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:google_fonts/google_fonts.dart';
import '../../core/theme.dart';
import '../../providers/app_providers.dart';
import '../../widgets/cv_widgets.dart';

/// Calm fake balance dashboard shown when the Panic PIN (9999) is entered.
/// Meanwhile, POST /api/v1/duress/trigger silently alerts the Trusted Guardian & Bank War Room.
class DecoyDashboardScreen extends ConsumerWidget {
  const DecoyDashboardScreen({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final txns = [
      ('Swiggy Instamart', '-₹340.00', 'Today'),
      ('Metro Card Recharge', '-₹200.00', 'Yesterday'),
      ('Mobile Prepaid Plan', '-₹299.00', '24 Dec'),
      ('Chai Point', '-₹120.00', '22 Dec'),
    ];

    return Scaffold(
      appBar: AppBar(
        title: const Text('My Savings Overview'),
        actions: [
          IconButton(
            tooltip: 'Lock',
            icon: const Icon(Icons.lock_outline),
            onPressed: () => ref.read(appSessionProvider.notifier).lockApp(),
          ),
        ],
      ),
      body: ListView(
        padding: const EdgeInsets.all(20),
        children: [
          GlassSurface(
            padding: const EdgeInsets.all(22),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const Text(
                  'Available Balance',
                  style: TextStyle(color: CVColors.textSecondary, fontSize: 13),
                ),
                const SizedBox(height: 8),
                Text(
                  '₹2,450.00',
                  style: GoogleFonts.jetBrainsMono(
                    fontSize: 34,
                    fontWeight: FontWeight.w700,
                    color: Colors.white,
                  ),
                ),
                const SizedBox(height: 6),
                const Text(
                  'Basic Savings Account · XXXX 4821',
                  style: TextStyle(color: CVColors.textMuted, fontSize: 12),
                ),
              ],
            ),
          ),
          const SizedBox(height: 20),
          const Text(
            'Recent Activity',
            style: TextStyle(fontSize: 15, fontWeight: FontWeight.w700),
          ),
          const SizedBox(height: 10),
          ...txns.map(
            (t) => Padding(
              padding: const EdgeInsets.only(bottom: 10),
              child: GlassSurface(
                padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 14),
                child: Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(t.$1, style: const TextStyle(fontWeight: FontWeight.w600)),
                        Text(
                          t.$3,
                          style: const TextStyle(fontSize: 12, color: CVColors.textMuted),
                        ),
                      ],
                    ),
                    Text(
                      t.$2,
                      style: GoogleFonts.jetBrainsMono(
                        color: CVColors.textSecondary,
                        fontWeight: FontWeight.w600,
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}
