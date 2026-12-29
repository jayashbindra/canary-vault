import 'dart:math' as math;
import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';
import '../core/theme.dart';

class GlassSurface extends StatelessWidget {
  const GlassSurface({
    super.key,
    required this.child,
    this.padding = const EdgeInsets.all(16),
    this.borderColor,
    this.fillColor,
  });

  final Widget child;
  final EdgeInsetsGeometry padding;
  final Color? borderColor;
  final Color? fillColor;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: padding,
      decoration: BoxDecoration(
        color: fillColor ?? CVColors.slate.withValues(alpha: 0.78),
        borderRadius: BorderRadius.circular(20),
        border: Border.all(color: borderColor ?? CVColors.slateBorder),
      ),
      child: child,
    );
  }
}

class CanaryShieldMark extends StatelessWidget {
  const CanaryShieldMark({super.key, this.size = 44});
  final double size;

  @override
  Widget build(BuildContext context) {
    return CustomPaint(
      size: Size.square(size),
      painter: _ShieldPainter(),
    );
  }
}

class _ShieldPainter extends CustomPainter {
  @override
  void paint(Canvas canvas, Size size) {
    final w = size.width;
    final h = size.height;
    final shieldPath = Path()
      ..moveTo(w * 0.5, h * 0.06)
      ..lineTo(w * 0.84, h * 0.2)
      ..lineTo(w * 0.84, h * 0.48)
      ..quadraticBezierTo(w * 0.84, h * 0.78, w * 0.5, h * 0.94)
      ..quadraticBezierTo(w * 0.16, h * 0.78, w * 0.16, h * 0.48)
      ..lineTo(w * 0.16, h * 0.2)
      ..close();

    canvas.drawPath(shieldPath, Paint()..color = CVColors.deep);
    canvas.drawPath(
      shieldPath,
      Paint()
        ..style = PaintingStyle.stroke
        ..strokeWidth = size.width * 0.055
        ..shader = const LinearGradient(
          colors: [CVColors.cyan, CVColors.indigo, CVColors.emerald],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ).createShader(Offset.zero & size),
    );

    canvas.drawCircle(
      Offset(w * 0.5, h * 0.47),
      w * 0.14,
      Paint()..color = CVColors.cyan,
    );
    canvas.drawRect(
      Rect.fromCenter(center: Offset(w * 0.5, h * 0.67), width: w * 0.065, height: h * 0.16),
      Paint()..color = CVColors.emerald,
    );
  }

  @override
  bool shouldRepaint(covariant CustomPainter oldDelegate) => false;
}

class SafetyScoreRing extends StatelessWidget {
  const SafetyScoreRing({super.key, required this.score, this.size = 172});
  final int score;
  final double size;

  @override
  Widget build(BuildContext context) {
    final color = score >= 75
        ? CVColors.emerald
        : score >= 45
            ? CVColors.amber
            : CVColors.crimson;

    return TweenAnimationBuilder<double>(
      tween: Tween(begin: 0, end: score.clamp(0, 100) / 100),
      duration: const Duration(milliseconds: 700),
      curve: Curves.easeOutCubic,
      builder: (context, value, _) {
        return SizedBox(
          width: size,
          height: size,
          child: CustomPaint(
            painter: _RingPainter(progress: value, color: color, strokeWidth: 12),
            child: Center(
              child: Column(
                mainAxisSize: MainAxisSize.min,
                children: [
                  Text(
                    '${(value * 100).round()}',
                    style: GoogleFonts.jetBrainsMono(
                      fontSize: 40,
                      fontWeight: FontWeight.w700,
                      color: Colors.white,
                    ),
                  ),
                  const Text(
                    'SAFETY SCORE',
                    style: TextStyle(
                      fontSize: 10,
                      letterSpacing: 1.5,
                      fontWeight: FontWeight.w600,
                      color: CVColors.textSecondary,
                    ),
                  ),
                ],
              ),
            ),
          ),
        );
      },
    );
  }
}

class HandshakeCountdownRing extends StatelessWidget {
  const HandshakeCountdownRing({
    super.key,
    required this.secondsRemaining,
    required this.code,
    this.totalSeconds = 30,
  });

  final int secondsRemaining;
  final String code;
  final int totalSeconds;

  @override
  Widget build(BuildContext context) {
    final progress = (secondsRemaining / totalSeconds).clamp(0.0, 1.0);
    final ringColor = secondsRemaining > 8 ? CVColors.cyan : CVColors.amber;

    return SizedBox(
      width: 230,
      height: 230,
      child: CustomPaint(
        painter: _RingPainter(progress: progress, color: ringColor, strokeWidth: 10),
        child: Center(
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              const Text(
                'MUTUAL CODE',
                style: TextStyle(
                  fontSize: 11,
                  letterSpacing: 1.6,
                  fontWeight: FontWeight.w600,
                  color: CVColors.cyan,
                ),
              ),
              const SizedBox(height: 8),
              Text(
                code,
                style: GoogleFonts.jetBrainsMono(
                  fontSize: 38,
                  fontWeight: FontWeight.w700,
                  letterSpacing: 6,
                  color: Colors.white,
                ),
              ),
              const SizedBox(height: 6),
              Text(
                '${secondsRemaining}s remaining',
                style: GoogleFonts.jetBrainsMono(
                  fontSize: 13,
                  color: ringColor,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _RingPainter extends CustomPainter {
  const _RingPainter({
    required this.progress,
    required this.color,
    required this.strokeWidth,
  });

  final double progress;
  final Color color;
  final double strokeWidth;

  @override
  void paint(Canvas canvas, Size size) {
    final center = Offset(size.width / 2, size.height / 2);
    final radius = (size.width - strokeWidth) / 2;

    canvas.drawCircle(
      center,
      radius,
      Paint()
        ..color = Colors.white.withValues(alpha: 0.08)
        ..style = PaintingStyle.stroke
        ..strokeWidth = strokeWidth,
    );

    canvas.drawArc(
      Rect.fromCircle(center: center, radius: radius),
      -math.pi / 2,
      2 * math.pi * progress,
      false,
      Paint()
        ..color = color
        ..style = PaintingStyle.stroke
        ..strokeCap = StrokeCap.round
        ..strokeWidth = strokeWidth,
    );
  }

  @override
  bool shouldRepaint(covariant _RingPainter oldDelegate) =>
      oldDelegate.progress != progress || oldDelegate.color != color;
}

class StatusPill extends StatelessWidget {
  const StatusPill({super.key, required this.label, required this.color});
  final String label;
  final Color color;

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(
        color: color.withValues(alpha: 0.14),
        borderRadius: BorderRadius.circular(999),
        border: Border.all(color: color.withValues(alpha: 0.35)),
      ),
      child: Text(
        label,
        style: TextStyle(
          color: color,
          fontSize: 11,
          fontWeight: FontWeight.w700,
          letterSpacing: 0.6,
        ),
      ),
    );
  }
}
