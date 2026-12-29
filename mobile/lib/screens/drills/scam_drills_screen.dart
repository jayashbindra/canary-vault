import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:google_fonts/google_fonts.dart';
import '../../core/theme.dart';
import '../../models/models.dart';
import '../../providers/app_providers.dart';
import '../../widgets/cv_widgets.dart';

class ScamDrillsScreen extends ConsumerStatefulWidget {
  const ScamDrillsScreen({super.key});

  @override
  ConsumerState<ScamDrillsScreen> createState() => _ScamDrillsScreenState();
}

class _ScamDrillsScreenState extends ConsumerState<ScamDrillsScreen> {
  List<DrillQuestionModel> _questions = [];
  int _current = 0;
  int _xp = 420;
  int _streak = 5;
  int? _selected;
  bool? _isCorrect;
  int? _correctIndex;
  String? _explanation;
  bool _loading = true;

  @override
  void initState() {
    super.initState();
    _loadDrills();
  }

  Future<void> _loadDrills() async {
    try {
      final res = await ref.read(apiClientProvider).getDrills();
      final list = (res['questions'] as List)
          .map((e) => DrillQuestionModel.fromJson(Map<String, dynamic>.from(e as Map)))
          .toList();
      setState(() {
        _questions = list;
        _xp = (res['xp_points'] as num?)?.toInt() ?? 420;
        _streak = (res['streak_days'] as num?)?.toInt() ?? 5;
        _loading = false;
      });
    } catch (_) {
      setState(() => _loading = false);
    }
  }

  Future<void> _submit(int optionIndex) async {
    if (_selected != null || _questions.isEmpty) return;
    final q = _questions[_current];
    setState(() => _selected = optionIndex);
    try {
      final res = await ref.read(apiClientProvider).answerDrill(q.id, optionIndex);
      setState(() {
        _isCorrect = res['is_correct'] == true;
        _correctIndex = (res['correct_index'] as num?)?.toInt();
        _explanation = res['explanation']?.toString();
        _xp = (res['total_xp'] as num?)?.toInt() ?? _xp;
        _streak = (res['streak_days'] as num?)?.toInt() ?? _streak;
      });
      await ref.read(appSessionProvider.notifier).refreshAll();
    } catch (_) {
      setState(() {
        _isCorrect = optionIndex == 0;
        _explanation = 'Connect to backend for live XP grading.';
      });
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: const Text('Weekly 60s Scam Drills'),
        actions: [
          Padding(
            padding: const EdgeInsets.only(right: 16),
            child: Center(
              child: Text(
                '$_xp XP · ${_streak}d',
                style: GoogleFonts.jetBrainsMono(
                  color: CVColors.cyan,
                  fontSize: 12,
                  fontWeight: FontWeight.w700,
                ),
              ),
            ),
          ),
        ],
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator(color: CVColors.cyan))
          : _questions.isEmpty
              ? const Center(
                  child: Text('Start the backend server to load Indian scam drills.'),
                )
              : _buildQuizBody(_questions[_current]),
    );
  }

  Widget _buildQuizBody(DrillQuestionModel q) {
    return ListView(
      padding: const EdgeInsets.all(18),
      children: [
        Row(
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            StatusPill(
              label: '${q.category.replaceAll('_', ' ').toUpperCase()} · +${q.xpReward} XP',
              color: CVColors.indigo,
            ),
            Text(
              '${_current + 1} / ${_questions.length}',
              style: GoogleFonts.jetBrainsMono(fontSize: 12, color: CVColors.textSecondary),
            ),
          ],
        ),
        const SizedBox(height: 12),
        Text(q.scenarioTitle, style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w800)),
        const SizedBox(height: 8),
        Text(q.promptText, style: const TextStyle(color: CVColors.textSecondary, fontSize: 13)),
        const SizedBox(height: 14),
        GlassSurface(
          fillColor: CVColors.obsidian,
          borderColor: CVColors.amber.withValues(alpha: 0.3),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                '${q.previewType} · ${q.previewSender}',
                style: GoogleFonts.jetBrainsMono(fontSize: 11, color: CVColors.amber),
              ),
              const SizedBox(height: 6),
              Text(q.previewMessage, style: const TextStyle(fontSize: 13, height: 1.4)),
            ],
          ),
        ),
        const SizedBox(height: 16),
        ...List.generate(q.options.length, (i) {
          Color? border;
          Color? fill;
          if (_selected != null) {
            if (i == _correctIndex) {
              border = CVColors.emerald;
              fill = CVColors.emerald.withValues(alpha: 0.14);
            } else if (i == _selected && _isCorrect == false) {
              border = CVColors.crimson;
              fill = CVColors.crimson.withValues(alpha: 0.14);
            }
          }
          return Padding(
            padding: const EdgeInsets.only(bottom: 10),
            child: InkWell(
              onTap: () => _submit(i),
              borderRadius: BorderRadius.circular(16),
              child: GlassSurface(
                borderColor: border,
                fillColor: fill,
                padding: const EdgeInsets.all(14),
                child: Text(q.options[i], style: const TextStyle(fontSize: 13, height: 1.35)),
              ),
            ),
          );
        }),
        if (_explanation != null) ...[
          const SizedBox(height: 8),
          GlassSurface(
            borderColor: (_isCorrect == true ? CVColors.emerald : CVColors.amber)
                .withValues(alpha: 0.5),
            child: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(
                  _isCorrect == true ? 'Spot on!' : 'Good catch to learn from:',
                  style: TextStyle(
                    fontWeight: FontWeight.w700,
                    color: _isCorrect == true ? CVColors.emerald : CVColors.amber,
                  ),
                ),
                const SizedBox(height: 6),
                Text(_explanation!, style: const TextStyle(fontSize: 13, height: 1.4)),
                const SizedBox(height: 12),
                SizedBox(
                  width: double.infinity,
                  child: FilledButton(
                    style: FilledButton.styleFrom(
                      backgroundColor: CVColors.cyan,
                      foregroundColor: CVColors.obsidian,
                    ),
                    onPressed: () {
                      setState(() {
                        _current = (_current + 1) % _questions.length;
                        _selected = null;
                        _isCorrect = null;
                        _correctIndex = null;
                        _explanation = null;
                      });
                    },
                    child: const Text('Next Scenario', style: TextStyle(fontWeight: FontWeight.w700)),
                  ),
                ),
              ],
            ),
          ),
        ],
      ],
    );
  }
}
