import 'dart:ui';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'core/theme.dart';
import 'providers/app_providers.dart';
import 'screens/aliases/alias_vault_screen.dart';
import 'screens/checker/scam_radar_screen.dart';
import 'screens/handshake/handshake_screen.dart';
import 'screens/home/home_screen.dart';
import 'screens/lock/decoy_dashboard_screen.dart';
import 'screens/lock/pin_lock_screen.dart';

void main() {
  WidgetsFlutterBinding.ensureInitialized();
  runApp(const ProviderScope(child: CanaryVaultApp()));
}

class CanaryVaultApp extends ConsumerWidget {
  const CanaryVaultApp({super.key});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final session = ref.watch(appSessionProvider);

    Widget home;
    switch (session.mode) {
      case LockMode.locked:
        home = const PinLockScreen();
      case LockMode.decoy:
        home = const DecoyDashboardScreen();
      case LockMode.vault:
        home = const VaultMainShell();
    }

    return MaterialApp(
      title: 'CanaryVault',
      debugShowCheckedModeBanner: false,
      theme: buildCanaryVaultTheme(),
      home: home,
    );
  }
}

class VaultMainShell extends StatefulWidget {
  const VaultMainShell({super.key});

  @override
  State<VaultMainShell> createState() => _VaultMainShellState();
}

class _VaultMainShellState extends State<VaultMainShell> {
  int _tabIndex = 0;

  @override
  Widget build(BuildContext context) {
    final screens = [
      HomeScreen(onNavigateTab: (i) => setState(() => _tabIndex = i)),
      const HandshakeScreen(),
      const ScamRadarScreen(),
      const AliasVaultScreen(),
    ];

    return Scaffold(
      extendBody: true,
      body: SafeArea(
        bottom: false,
        child: IndexedStack(index: _tabIndex, children: screens),
      ),
      bottomNavigationBar: Padding(
        padding: const EdgeInsets.fromLTRB(16, 0, 16, 14),
        child: ClipRRect(
          borderRadius: BorderRadius.circular(24),
          child: BackdropFilter(
            filter: ImageFilter.blur(sigmaX: 14, sigmaY: 14),
            child: Container(
              height: 64,
              decoration: BoxDecoration(
                color: CVColors.slate.withValues(alpha: 0.88),
                borderRadius: BorderRadius.circular(24),
                border: Border.all(color: Colors.white.withValues(alpha: 0.1)),
              ),
              child: Row(
                mainAxisAlignment: MainAxisAlignment.spaceAround,
                children: [
                  _navItem(0, Icons.shield_outlined, 'Home'),
                  _navItem(1, Icons.phone_in_talk_outlined, 'Verify'),
                  _navItem(2, Icons.qr_code_scanner, 'Scan'),
                  _navItem(3, Icons.alternate_email, 'Aliases'),
                ],
              ),
            ),
          ),
        ),
      ),
    );
  }

  Widget _navItem(int idx, IconData icon, String label) {
    final active = _tabIndex == idx;
    final color = active ? CVColors.cyan : CVColors.textMuted;
    return InkWell(
      onTap: () => setState(() => _tabIndex = idx),
      borderRadius: BorderRadius.circular(16),
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(icon, size: 22, color: color),
            const SizedBox(height: 2),
            Text(
              label,
              style: TextStyle(
                fontSize: 10,
                color: color,
                fontWeight: active ? FontWeight.w700 : FontWeight.w500,
              ),
            ),
          ],
        ),
      ),
    );
  }
}
