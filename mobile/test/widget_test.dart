import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:canaryvault_mobile/main.dart';
import 'package:canaryvault_mobile/widgets/cv_widgets.dart';

void main() {
  testWidgets('PinLockScreen renders CanaryVault branding and demo keypad', (tester) async {
    await tester.pumpWidget(const ProviderScope(child: CanaryVaultApp()));
    await tester.pump();

    expect(find.text('CanaryVault'), findsOneWidget);
    expect(find.text('Enter app-lock PIN (never your UPI PIN)'), findsOneWidget);
    expect(find.text('1'), findsOneWidget);
    expect(find.text('9'), findsOneWidget);
  });

  testWidgets('SafetyScoreRing and HandshakeCountdownRing render values', (tester) async {
    await tester.pumpWidget(
      const MaterialApp(
        home: Scaffold(
          body: Column(
            children: [
              SafetyScoreRing(score: 88),
              HandshakeCountdownRing(secondsRemaining: 24, code: '482910'),
            ],
          ),
        ),
      ),
    );
    await tester.pumpAndSettle();

    expect(find.text('88'), findsOneWidget);
    expect(find.text('482910'), findsOneWidget);
    expect(find.text('24s remaining'), findsOneWidget);
  });
}
