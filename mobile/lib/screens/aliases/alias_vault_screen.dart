import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:google_fonts/google_fonts.dart';
import '../../core/theme.dart';
import '../../providers/app_providers.dart';
import '../../widgets/cv_widgets.dart';

class AliasVaultScreen extends ConsumerStatefulWidget {
  const AliasVaultScreen({super.key});

  @override
  ConsumerState<AliasVaultScreen> createState() => _AliasVaultScreenState();
}

class _AliasVaultScreenState extends ConsumerState<AliasVaultScreen> {
  final TextEditingController _bankCtrl = TextEditingController();
  final TextEditingController _purposeCtrl = TextEditingController(text: 'Loan Application');
  bool _creating = false;

  @override
  void dispose() {
    _bankCtrl.dispose();
    _purposeCtrl.dispose();
    super.dispose();
  }

  Future<void> _createAlias() async {
    if (_bankCtrl.text.trim().isEmpty) return;
    setState(() => _creating = true);
    try {
      await ref
          .read(appSessionProvider.notifier)
          .createAlias(_bankCtrl.text.trim(), _purposeCtrl.text.trim());
      _bankCtrl.clear();
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Isolated bank alias created!')),
        );
      }
    } finally {
      if (mounted) setState(() => _creating = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final session = ref.watch(appSessionProvider);

    return Scaffold(
      appBar: AppBar(title: const Text('Alias Identity Vault')),
      body: RefreshIndicator(
        color: CVColors.cyan,
        onRefresh: () => ref.read(appSessionProvider.notifier).refreshAll(),
        child: ListView(
          padding: const EdgeInsets.fromLTRB(18, 12, 18, 108),
          children: [
            GlassSurface(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  const Text(
                    'Generate Bank Alias',
                    style: TextStyle(fontSize: 15, fontWeight: FontWeight.w700),
                  ),
                  const SizedBox(height: 10),
                  TextField(
                    controller: _bankCtrl,
                    decoration: const InputDecoration(hintText: 'Bank / App (e.g., Axis Bank)'),
                  ),
                  const SizedBox(height: 8),
                  TextField(
                    controller: _purposeCtrl,
                    decoration: const InputDecoration(hintText: 'Purpose (e.g., Credit Card)'),
                  ),
                  const SizedBox(height: 10),
                  SizedBox(
                    width: double.infinity,
                    child: FilledButton.icon(
                      style: FilledButton.styleFrom(
                        backgroundColor: CVColors.cyan,
                        foregroundColor: CVColors.obsidian,
                      ),
                      onPressed: _creating ? null : _createAlias,
                      icon: const Icon(Icons.add),
                      label: const Text(
                        'Create Isolated Alias',
                        style: TextStyle(fontWeight: FontWeight.w700),
                      ),
                    ),
                  ),
                ],
              ),
            ),
            const SizedBox(height: 16),
            ...session.aliases.map((alias) {
              final isLeaked = alias.status == 'leaked';
              final isKilled = alias.status == 'killed';
              final color = isLeaked
                  ? CVColors.crimson
                  : isKilled
                      ? CVColors.textMuted
                      : CVColors.emerald;
              return Padding(
                padding: const EdgeInsets.only(bottom: 12),
                child: GlassSurface(
                  borderColor: isLeaked ? CVColors.crimson.withValues(alpha: 0.6) : null,
                  fillColor: isLeaked ? CVColors.crimson.withValues(alpha: 0.1) : null,
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Text(
                            alias.bankOrVendor,
                            style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 15),
                          ),
                          StatusPill(
                            label: isLeaked ? 'CONFIRMED LEAK' : alias.status.toUpperCase(),
                            color: color,
                          ),
                        ],
                      ),
                      const SizedBox(height: 4),
                      Text(
                        alias.purpose,
                        style: const TextStyle(fontSize: 12, color: CVColors.textSecondary),
                      ),
                      const SizedBox(height: 10),
                      Container(
                        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
                        decoration: BoxDecoration(
                          color: CVColors.obsidian,
                          borderRadius: BorderRadius.circular(10),
                        ),
                        child: Row(
                          children: [
                            Expanded(
                              child: Text(
                                alias.aliasEmail,
                                style: GoogleFonts.jetBrainsMono(
                                  fontSize: 12,
                                  color: CVColors.cyan,
                                ),
                              ),
                            ),
                            IconButton(
                              visualDensity: VisualDensity.compact,
                              icon: const Icon(Icons.copy, size: 16, color: CVColors.textSecondary),
                              onPressed: () {
                                Clipboard.setData(ClipboardData(text: alias.aliasEmail));
                                ScaffoldMessenger.of(context).showSnackBar(
                                  const SnackBar(content: Text('Alias copied to clipboard')),
                                );
                              },
                            ),
                          ],
                        ),
                      ),
                      if (alias.leakSource != null) ...[
                        const SizedBox(height: 8),
                        Text(
                          'Data leak traced to: ${alias.leakSource}',
                          style: const TextStyle(
                            fontSize: 12,
                            color: CVColors.crimson,
                            fontWeight: FontWeight.w600,
                          ),
                        ),
                      ],
                      if (!isKilled) ...[
                        const SizedBox(height: 10),
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text(
                              '${alias.forwardedCount} forwarded',
                              style: GoogleFonts.jetBrainsMono(
                                fontSize: 11,
                                color: CVColors.textMuted,
                              ),
                            ),
                            TextButton.icon(
                              onPressed: () =>
                                  ref.read(appSessionProvider.notifier).killAlias(alias.id),
                              icon: const Icon(Icons.power_settings_new,
                                  color: CVColors.crimson, size: 16),
                              label: const Text(
                                '1-Tap Kill Switch',
                                style: TextStyle(color: CVColors.crimson, fontWeight: FontWeight.w700),
                              ),
                            ),
                          ],
                        ),
                      ],
                    ],
                  ),
                ),
              );
            }),
          ],
        ),
      ),
    );
  }
}
