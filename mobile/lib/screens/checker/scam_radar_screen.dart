import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:google_fonts/google_fonts.dart';
import 'package:mobile_scanner/mobile_scanner.dart';
import '../../core/theme.dart';
import '../../models/models.dart';
import '../../providers/app_providers.dart';
import '../../widgets/cv_widgets.dart';

class ScamRadarScreen extends ConsumerStatefulWidget {
  const ScamRadarScreen({super.key});

  @override
  ConsumerState<ScamRadarScreen> createState() => _ScamRadarScreenState();
}

class _ScamRadarScreenState extends ConsumerState<ScamRadarScreen>
    with SingleTickerProviderStateMixin {
  late final TabController _tabs;
  final TextEditingController _inputCtrl = TextEditingController();
  String _inputType = 'upi';
  ScamCheckModel? _result;
  bool _checking = false;
  bool _cameraActive = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _tabs = TabController(length: 2, vsync: this);
  }

  @override
  void dispose() {
    _tabs.dispose();
    _inputCtrl.dispose();
    super.dispose();
  }

  Future<void> _analyze(String value, {String? overrideType}) async {
    final trimmed = value.trim();
    if (trimmed.length < 3) {
      setState(() => _error = 'Enter a UPI ID, phone, URL, or SMS text.');
      return;
    }
    setState(() {
      _checking = true;
      _error = null;
    });
    try {
      final api = ref.read(apiClientProvider);
      final json = await api.checkScam(overrideType ?? _inputType, trimmed);
      setState(() => _result = ScamCheckModel.fromJson(json));
    } catch (e) {
      setState(() => _error = 'Could not reach backend analyzer. Check API_BASE_URL.');
    } finally {
      if (mounted) setState(() => _checking = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final session = ref.watch(appSessionProvider);

    return Scaffold(
      appBar: AppBar(
        title: const Text('Pre-Payment & Scam Radar'),
        bottom: TabBar(
          controller: _tabs,
          indicatorColor: CVColors.cyan,
          labelColor: CVColors.cyan,
          unselectedLabelColor: CVColors.textSecondary,
          tabs: const [
            Tab(icon: Icon(Icons.qr_code_scanner), text: 'Scanner'),
            Tab(icon: Icon(Icons.radar), text: 'India Radar'),
          ],
        ),
      ),
      body: TabBarView(
        controller: _tabs,
        children: [
          ListView(
            padding: const EdgeInsets.fromLTRB(18, 16, 18, 108),
            children: [
              // QR Scanner Preview with emulator/web safe toggle
              GlassSurface(
                padding: const EdgeInsets.all(14),
                child: Column(
                  children: [
                    if (_cameraActive && !kIsWeb)
                      SizedBox(
                        height: 200,
                        child: ClipRRect(
                          borderRadius: BorderRadius.circular(14),
                          child: MobileScanner(
                            onDetect: (capture) {
                              final raw = capture.barcodes.firstOrNull?.rawValue;
                              if (raw != null && raw.isNotEmpty) {
                                setState(() {
                                  _cameraActive = false;
                                  _inputCtrl.text = raw;
                                  _inputType = 'qr';
                                });
                                _analyze(raw, overrideType: 'qr');
                              }
                            },
                          ),
                        ),
                      )
                    else
                      Container(
                        height: 112,
                        width: double.infinity,
                        decoration: BoxDecoration(
                          color: CVColors.obsidian,
                          borderRadius: BorderRadius.circular(14),
                          border: Border.all(color: CVColors.cyan.withValues(alpha: 0.25)),
                        ),
                        child: Column(
                          mainAxisAlignment: MainAxisAlignment.center,
                          children: [
                            const Icon(Icons.qr_code_scanner, color: CVColors.cyan, size: 32),
                            const SizedBox(height: 6),
                            TextButton(
                              onPressed: () => setState(() => _cameraActive = !kIsWeb),
                              child: Text(
                                kIsWeb
                                    ? 'Camera scan available on Android/iOS — use paste below'
                                    : 'Tap to Launch Live QR Camera',
                                style: const TextStyle(fontSize: 12, color: CVColors.cyan),
                              ),
                            ),
                          ],
                        ),
                      ),
                  ],
                ),
              ),
              const SizedBox(height: 14),

              // Input type selector
              Wrap(
                spacing: 8,
                children: ['upi', 'sms', 'url', 'qr'].map((t) {
                  final selected = _inputType == t;
                  return ChoiceChip(
                    label: Text(t.toUpperCase()),
                    selected: selected,
                    selectedColor: CVColors.cyan.withValues(alpha: 0.25),
                    onSelected: (_) => setState(() => _inputType = t),
                  );
                }).toList(),
              ),
              const SizedBox(height: 10),

              TextField(
                controller: _inputCtrl,
                maxLines: _inputType == 'sms' ? 3 : 1,
                style: GoogleFonts.jetBrainsMono(fontSize: 13),
                decoration: const InputDecoration(
                  hintText: 'Paste UPI ID, QR string, SMS, or URL...',
                ),
              ),
              const SizedBox(height: 10),
              FilledButton.icon(
                style: FilledButton.styleFrom(
                  backgroundColor: CVColors.cyan,
                  foregroundColor: CVColors.obsidian,
                  padding: const EdgeInsets.symmetric(vertical: 14),
                ),
                onPressed: _checking ? null : () => _analyze(_inputCtrl.text),
                icon: _checking
                    ? const SizedBox(
                        width: 16,
                        height: 16,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : const Icon(Icons.shield_outlined),
                label: const Text('Analyze Trust Score', style: TextStyle(fontWeight: FontWeight.w700)),
              ),
              const SizedBox(height: 10),
              Wrap(
                spacing: 8,
                runSpacing: 6,
                children: [
                  ActionChip(
                    label: const Text('Mule UPI sample', style: TextStyle(fontSize: 11)),
                    onPressed: () {
                      _inputCtrl.text = 'kyc.help.hdfc99@okaxis';
                      setState(() => _inputType = 'upi');
                      _analyze(_inputCtrl.text, overrideType: 'upi');
                    },
                  ),
                  ActionChip(
                    label: const Text('QR Trap sample', style: TextStyle(fontSize: 11)),
                    onPressed: () {
                      _inputCtrl.text =
                          'upi://pay?pa=olx.refund.help@ybl&am=15000&tn=receive%20refund';
                      setState(() => _inputType = 'qr');
                      _analyze(_inputCtrl.text, overrideType: 'qr');
                    },
                  ),
                ],
              ),
              if (_error != null) ...[
                const SizedBox(height: 12),
                Text(_error!, style: const TextStyle(color: CVColors.crimson, fontSize: 12)),
              ],
              if (_result != null) ...[
                const SizedBox(height: 16),
                _buildResultCard(_result!),
              ],
            ],
          ),
          ListView.builder(
            padding: const EdgeInsets.fromLTRB(18, 16, 18, 108),
            itemCount: session.radar.length,
            itemBuilder: (context, idx) {
              final r = session.radar[idx];
              return Padding(
                padding: const EdgeInsets.only(bottom: 12),
                child: GlassSurface(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          StatusPill(
                            label: r.category.replaceAll('_', ' ').toUpperCase(),
                            color: r.moneyLost ? CVColors.crimson : CVColors.amber,
                          ),
                          Text(
                            '${r.reportCount} reports',
                            style: GoogleFonts.jetBrainsMono(
                              fontSize: 11,
                              color: Colors.white,
                              fontWeight: FontWeight.w600,
                            ),
                          ),
                        ],
                      ),
                      const SizedBox(height: 8),
                      Text(r.title, style: const TextStyle(fontWeight: FontWeight.w700)),
                      const SizedBox(height: 4),
                      Text(
                        r.description,
                        style: const TextStyle(fontSize: 12, color: CVColors.textSecondary),
                      ),
                      const SizedBox(height: 8),
                      Text(
                        '${r.scammerIdentifier} · ${r.region}',
                        style: GoogleFonts.jetBrainsMono(
                          fontSize: 11,
                          color: CVColors.crimson,
                        ),
                      ),
                    ],
                  ),
                ),
              );
            },
          ),
        ],
      ),
    );
  }

  Widget _buildResultCard(ScamCheckModel res) {
    final color = res.riskLevel == 'green'
        ? CVColors.emerald
        : res.riskLevel == 'yellow'
            ? CVColors.amber
            : CVColors.crimson;
    return GlassSurface(
      borderColor: color.withValues(alpha: 0.5),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              StatusPill(label: res.riskLevel.toUpperCase(), color: color),
              Text(
                '${res.trustScore}/100',
                style: GoogleFonts.jetBrainsMono(
                  fontSize: 28,
                  fontWeight: FontWeight.w700,
                  color: color,
                ),
              ),
            ],
          ),
          const SizedBox(height: 10),
          Text(res.verdict, style: const TextStyle(fontSize: 15, fontWeight: FontWeight.w700)),
          const SizedBox(height: 10),
          ...res.reasons.map(
            (reason) => Padding(
              padding: const EdgeInsets.only(bottom: 6),
              child: Row(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text('• ', style: TextStyle(color: color, fontWeight: FontWeight.bold)),
                  Expanded(
                    child: Text(reason, style: const TextStyle(fontSize: 12, height: 1.4)),
                  ),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}
