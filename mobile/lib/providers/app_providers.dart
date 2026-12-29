import 'dart:async';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../core/api_client.dart';
import '../core/storage.dart';
import '../core/ws_client.dart';
import '../models/models.dart';

final storageProvider = Provider<SecureVaultStorage>((ref) => SecureVaultStorage());

final apiClientProvider = Provider<ApiClient>(
  (ref) => ApiClient(ref.watch(storageProvider)),
);

enum LockMode { locked, vault, decoy }

class AppSessionState {
  const AppSessionState({
    this.mode = LockMode.locked,
    this.user,
    this.overview,
    this.aliases = const [],
    this.radar = const [],
    this.activeHandshake,
    this.handshakeSeconds = 0,
    this.latestLeakBanner,
    this.loading = false,
    this.error,
  });

  final LockMode mode;
  final UserProfile? user;
  final VaultOverviewModel? overview;
  final List<BankAliasModel> aliases;
  final List<RadarReportModel> radar;
  final HandshakeModel? activeHandshake;
  final int handshakeSeconds;
  final String? latestLeakBanner;
  final bool loading;
  final String? error;

  AppSessionState copyWith({
    LockMode? mode,
    UserProfile? user,
    VaultOverviewModel? overview,
    List<BankAliasModel>? aliases,
    List<RadarReportModel>? radar,
    HandshakeModel? activeHandshake,
    bool clearHandshake = false,
    int? handshakeSeconds,
    String? latestLeakBanner,
    bool clearLeakBanner = false,
    bool? loading,
    String? error,
    bool clearError = false,
  }) =>
      AppSessionState(
        mode: mode ?? this.mode,
        user: user ?? this.user,
        overview: overview ?? this.overview,
        aliases: aliases ?? this.aliases,
        radar: radar ?? this.radar,
        activeHandshake: clearHandshake ? null : (activeHandshake ?? this.activeHandshake),
        handshakeSeconds: handshakeSeconds ?? this.handshakeSeconds,
        latestLeakBanner:
            clearLeakBanner ? null : (latestLeakBanner ?? this.latestLeakBanner),
        loading: loading ?? this.loading,
        error: clearError ? null : (error ?? this.error),
      );
}

class AppSessionController extends StateNotifier<AppSessionState> {
  AppSessionController(this._api, this._storage) : super(const AppSessionState());

  final ApiClient _api;
  final SecureVaultStorage _storage;
  final UserWebSocketClient _ws = UserWebSocketClient();
  Timer? _countdownTimer;

  /// Pure PIN evaluator used both offline/demo and backed by POST /api/v1/auth/verify-pin.
  /// Normal PIN (1234) opens the real vault. Panic PIN (9999) opens the calm Decoy Dashboard
  /// while silently firing POST /api/v1/duress/trigger in the background.
  Future<LockMode?> submitPin(String pin) async {
    state = state.copyWith(loading: true, clearError: true);

    if (pin != '1234' && pin != '9999') {
      // Allow server check if a user is already authenticated, else fast feedback.
      if (state.user != null) {
        try {
          final res = await _api.verifyPin(pin);
          if (res['mode'] == 'invalid') {
            state = state.copyWith(loading: false, error: 'Incorrect PIN. Try again.');
            return null;
          }
        } catch (_) {
          state = state.copyWith(loading: false, error: 'Incorrect PIN. Try again.');
          return null;
        }
      } else {
        state = state.copyWith(loading: false, error: 'Incorrect PIN. Try 1234 (Normal) or 9999 (Panic).');
        return null;
      }
    }

    // Attempt backend demo login silently so REST + WS sync seamlessly.
    try {
      final auth = await _api.demoLoginCitizen();
      final token = auth['access_token']?.toString() ?? '';
      final userJson = Map<String, dynamic>.from(auth['user'] as Map);
      final user = UserProfile.fromJson(userJson);
      await _storage.write(SecureVaultStorage.tokenKey, token);
      await _storage.write(SecureVaultStorage.userIdKey, user.id);
      await _storage.write(SecureVaultStorage.userNameKey, user.fullName);
      await _storage.write(SecureVaultStorage.customerIdKey, user.bankCustomerId);

      if (pin == '9999') {
        // Silent background escalation — NEVER show an error or alert on the decoy screen!
        unawaited(_api.triggerDuressSilent().catchError((_) {}));
        state = state.copyWith(mode: LockMode.decoy, user: user, loading: false);
        return LockMode.decoy;
      }

      state = state.copyWith(mode: LockMode.vault, user: user, loading: false);
      _connectStream(user.id);
      await refreshAll();
      return LockMode.vault;
    } catch (_) {
      // Graceful offline fallback so UI demo works even without active Wi-Fi.
      if (pin == '9999') {
        state = state.copyWith(mode: LockMode.decoy, loading: false);
        return LockMode.decoy;
      }
      state = state.copyWith(
        mode: LockMode.vault,
        loading: false,
        user: const UserProfile(
          id: 'offline-demo',
          email: 'aarav.sharma@demo.canaryvault.in',
          fullName: 'Aarav Sharma',
          bankCustomerId: 'CV-HDFC-10482',
          role: 'citizen',
          safetyScore: 90,
          xpPoints: 420,
          streakDays: 5,
        ),
        overview: const VaultOverviewModel(
          safetyScore: 90,
          activeAliases: 4,
          leakedAliases: 0,
          totalScamChecks: 3,
          guardiansCount: 1,
          xpPoints: 420,
          streakDays: 5,
        ),
        error: 'Backend unreachable — showing offline preview.',
      );
      return LockMode.vault;
    }
  }

  void _connectStream(String userId) {
    _ws.connect(userId, (event, data) {
      if (event == 'HANDSHAKE_CODE' && data.isNotEmpty) {
        final hs = HandshakeModel.fromJson(data);
        _startCountdown(hs);
      } else if (event == 'HANDSHAKE_VERIFIED') {
        _countdownTimer?.cancel();
        state = state.copyWith(clearHandshake: true, handshakeSeconds: 0);
        unawaited(refreshAll());
      } else if (event == 'ALIAS_LEAK_CONFIRMED') {
        final src = data['leak_source']?.toString() ?? 'Unknown Bank';
        final alias = data['alias_email']?.toString() ?? '';
        state = state.copyWith(
          latestLeakBanner: 'CONFIRMED LEAK from $src ($alias)',
        );
        unawaited(refreshAll());
      } else if (event == 'SAFETY_SCORE_UPDATED' || event == 'ALIAS_KILLED') {
        unawaited(refreshAll());
      }
    });
  }

  void _startCountdown(HandshakeModel hs) {
    _countdownTimer?.cancel();
    state = state.copyWith(activeHandshake: hs, handshakeSeconds: hs.secondsRemaining);
    _countdownTimer = Timer.periodic(const Duration(seconds: 1), (timer) {
      final next = state.handshakeSeconds - 1;
      if (next <= 0) {
        timer.cancel();
        state = state.copyWith(clearHandshake: true, handshakeSeconds: 0);
      } else {
        state = state.copyWith(handshakeSeconds: next);
      }
    });
  }

  Future<void> refreshAll() async {
    try {
      final ovJson = await _api.getVaultOverview();
      final aliasesJson = await _api.getAliases();
      final radarJson = await _api.getRadar();

      final ov = VaultOverviewModel.fromJson(ovJson);
      final aliases = aliasesJson
          .map((e) => BankAliasModel.fromJson(Map<String, dynamic>.from(e as Map)))
          .toList();
      final radar = radarJson
          .map((e) => RadarReportModel.fromJson(Map<String, dynamic>.from(e as Map)))
          .toList();

      state = state.copyWith(
        overview: ov,
        aliases: aliases,
        radar: radar,
        clearError: true,
      );
      if (ov.activeHandshake != null && ov.activeHandshake!.status == 'active') {
        _startCountdown(ov.activeHandshake!);
      }
    } catch (_) {
      // preserve prior state
    }
  }

  Future<void> createAlias(String bank, String purpose) async {
    await _api.createAlias(bank, purpose);
    await refreshAll();
  }

  Future<void> killAlias(String aliasId) async {
    await _api.killAlias(aliasId);
    state = state.copyWith(clearLeakBanner: true);
    await refreshAll();
  }

  Future<void> confirmActiveHandshake() async {
    final hs = state.activeHandshake;
    if (hs == null) return;
    await _api.confirmHandshake(hs.id);
    _countdownTimer?.cancel();
    state = state.copyWith(clearHandshake: true, handshakeSeconds: 0);
    await refreshAll();
  }

  void lockApp() {
    _countdownTimer?.cancel();
    _ws.dispose();
    state = const AppSessionState(mode: LockMode.locked);
  }

  @override
  void dispose() {
    _countdownTimer?.cancel();
    _ws.dispose();
    super.dispose();
  }
}

final appSessionProvider =
    StateNotifierProvider<AppSessionController, AppSessionState>((ref) {
  return AppSessionController(
    ref.watch(apiClientProvider),
    ref.watch(storageProvider),
  );
});
