import 'package:flutter/material.dart';
import 'package:google_fonts/google_fonts.dart';

/// CanaryVault Obsidian cyber-defense design tokens matching the Next.js Web app.
class CVColors {
  static const Color obsidian = Color(0xFF070B14);
  static const Color deep = Color(0xFF0A101D);
  static const Color slate = Color(0xFF111827);
  static const Color slateBorder = Color(0x18FFFFFF);
  static const Color textPrimary = Color(0xFFF1F5F9);
  static const Color textSecondary = Color(0xFF94A3B8);
  static const Color textMuted = Color(0xFF64748B);

  static const Color emerald = Color(0xFF10B981);
  static const Color amber = Color(0xFFF59E0B);
  static const Color crimson = Color(0xFFEF4444);
  static const Color cyan = Color(0xFF06B6D4);
  static const Color indigo = Color(0xFF6366F1);
}

ThemeData buildCanaryVaultTheme() {
  final base = ThemeData.dark(useMaterial3: true);
  final textTheme = GoogleFonts.plusJakartaSansTextTheme(base.textTheme).apply(
    bodyColor: CVColors.textPrimary,
    displayColor: CVColors.textPrimary,
  );

  return base.copyWith(
    scaffoldBackgroundColor: CVColors.obsidian,
    textTheme: textTheme,
    colorScheme: const ColorScheme.dark(
      primary: CVColors.cyan,
      secondary: CVColors.emerald,
      error: CVColors.crimson,
      surface: CVColors.slate,
      onSurface: CVColors.textPrimary,
    ),
    cardTheme: CardThemeData(
      color: CVColors.slate.withValues(alpha: 0.85),
      elevation: 0,
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(18),
        side: const BorderSide(color: CVColors.slateBorder),
      ),
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: CVColors.obsidian.withValues(alpha: 0.85),
      contentPadding: const EdgeInsets.symmetric(horizontal: 14, vertical: 14),
      border: OutlineInputBorder(
        borderRadius: BorderRadius.circular(14),
        borderSide: const BorderSide(color: CVColors.slateBorder),
      ),
      enabledBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(14),
        borderSide: const BorderSide(color: CVColors.slateBorder),
      ),
      focusedBorder: OutlineInputBorder(
        borderRadius: BorderRadius.circular(14),
        borderSide: const BorderSide(color: CVColors.cyan),
      ),
      hintStyle: const TextStyle(color: CVColors.textMuted),
    ),
    appBarTheme: AppBarTheme(
      backgroundColor: CVColors.obsidian.withValues(alpha: 0.92),
      elevation: 0,
      centerTitle: false,
      titleTextStyle: GoogleFonts.plusJakartaSans(
        fontSize: 18,
        fontWeight: FontWeight.w700,
        color: CVColors.textPrimary,
      ),
    ),
  );
}
