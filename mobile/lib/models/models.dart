class UserProfile {
  const UserProfile({
    required this.id,
    required this.email,
    required this.fullName,
    required this.bankCustomerId,
    required this.role,
    required this.safetyScore,
    required this.xpPoints,
    required this.streakDays,
  });

  final String id;
  final String email;
  final String fullName;
  final String bankCustomerId;
  final String role;
  final int safetyScore;
  final int xpPoints;
  final int streakDays;

  factory UserProfile.fromJson(Map<String, dynamic> json) => UserProfile(
        id: json['id']?.toString() ?? '',
        email: json['email']?.toString() ?? '',
        fullName: json['full_name']?.toString() ?? 'Citizen',
        bankCustomerId: json['bank_customer_id']?.toString() ?? '',
        role: json['role']?.toString() ?? 'citizen',
        safetyScore: (json['safety_score'] as num?)?.toInt() ?? 0,
        xpPoints: (json['xp_points'] as num?)?.toInt() ?? 0,
        streakDays: (json['streak_days'] as num?)?.toInt() ?? 0,
      );
}

class HandshakeModel {
  const HandshakeModel({
    required this.id,
    required this.bankName,
    required this.agentId,
    required this.agentName,
    required this.department,
    required this.reason,
    required this.currentCode,
    required this.secondsRemaining,
    required this.status,
  });

  final String id;
  final String bankName;
  final String agentId;
  final String agentName;
  final String department;
  final String reason;
  final String currentCode;
  final int secondsRemaining;
  final String status;

  factory HandshakeModel.fromJson(Map<String, dynamic> json) => HandshakeModel(
        id: json['id']?.toString() ?? '',
        bankName: json['bank_name']?.toString() ?? 'HDFC Bank',
        agentId: json['agent_id']?.toString() ?? '',
        agentName: json['agent_name']?.toString() ?? '',
        department: json['department']?.toString() ?? '',
        reason: json['reason']?.toString() ?? '',
        currentCode: json['current_code']?.toString() ?? '------',
        secondsRemaining: (json['seconds_remaining'] as num?)?.toInt() ?? 30,
        status: json['status']?.toString() ?? 'active',
      );
}

class BankAliasModel {
  const BankAliasModel({
    required this.id,
    required this.aliasEmail,
    required this.bankOrVendor,
    required this.purpose,
    required this.status,
    required this.forwardedCount,
    this.leakSource,
  });

  final String id;
  final String aliasEmail;
  final String bankOrVendor;
  final String purpose;
  final String status;
  final int forwardedCount;
  final String? leakSource;

  factory BankAliasModel.fromJson(Map<String, dynamic> json) => BankAliasModel(
        id: json['id']?.toString() ?? '',
        aliasEmail: json['alias_email']?.toString() ?? '',
        bankOrVendor: json['bank_or_vendor']?.toString() ?? '',
        purpose: json['purpose']?.toString() ?? '',
        status: json['status']?.toString() ?? 'active',
        forwardedCount: (json['forwarded_count'] as num?)?.toInt() ?? 0,
        leakSource: json['leak_source']?.toString(),
      );
}

class ScamCheckModel {
  const ScamCheckModel({
    required this.inputType,
    required this.inputMasked,
    required this.trustScore,
    required this.riskLevel,
    required this.verdict,
    required this.category,
    required this.reasons,
    required this.recommendations,
  });

  final String inputType;
  final String inputMasked;
  final int trustScore;
  final String riskLevel;
  final String verdict;
  final String category;
  final List<String> reasons;
  final List<String> recommendations;

  factory ScamCheckModel.fromJson(Map<String, dynamic> json) => ScamCheckModel(
        inputType: json['input_type']?.toString() ?? '',
        inputMasked: json['input_value_masked']?.toString() ?? '',
        trustScore: (json['trust_score'] as num?)?.toInt() ?? 0,
        riskLevel: json['risk_level']?.toString() ?? 'yellow',
        verdict: json['verdict']?.toString() ?? '',
        category: json['category']?.toString() ?? 'general',
        reasons: (json['reasons'] as List?)?.map((e) => e.toString()).toList() ?? const [],
        recommendations:
            (json['recommendations'] as List?)?.map((e) => e.toString()).toList() ?? const [],
      );
}

class RadarReportModel {
  const RadarReportModel({
    required this.id,
    required this.category,
    required this.title,
    required this.description,
    required this.scammerIdentifier,
    required this.reportCount,
    required this.region,
    required this.moneyLost,
  });

  final String id;
  final String category;
  final String title;
  final String description;
  final String scammerIdentifier;
  final int reportCount;
  final String region;
  final bool moneyLost;

  factory RadarReportModel.fromJson(Map<String, dynamic> json) => RadarReportModel(
        id: json['id']?.toString() ?? '',
        category: json['category']?.toString() ?? '',
        title: json['title']?.toString() ?? '',
        description: json['description']?.toString() ?? '',
        scammerIdentifier: json['scammer_identifier']?.toString() ?? '',
        reportCount: (json['report_count'] as num?)?.toInt() ?? 0,
        region: json['region']?.toString() ?? '',
        moneyLost: json['money_lost'] == true,
      );
}

class DrillQuestionModel {
  const DrillQuestionModel({
    required this.id,
    required this.category,
    required this.scenarioTitle,
    required this.promptText,
    required this.previewType,
    required this.previewSender,
    required this.previewMessage,
    required this.options,
    required this.xpReward,
    required this.difficulty,
  });

  final String id;
  final String category;
  final String scenarioTitle;
  final String promptText;
  final String previewType;
  final String previewSender;
  final String previewMessage;
  final List<String> options;
  final int xpReward;
  final String difficulty;

  factory DrillQuestionModel.fromJson(Map<String, dynamic> json) {
    final preview = json['channel_preview'] is Map
        ? Map<String, dynamic>.from(json['channel_preview'] as Map)
        : <String, dynamic>{};
    return DrillQuestionModel(
      id: json['id']?.toString() ?? '',
      category: json['category']?.toString() ?? '',
      scenarioTitle: json['scenario_title']?.toString() ?? '',
      promptText: json['prompt_text']?.toString() ?? '',
      previewType: preview['type']?.toString() ?? 'SMS',
      previewSender: preview['sender']?.toString() ?? 'Unknown',
      previewMessage: preview['message']?.toString() ?? '',
      options: (json['options'] as List?)?.map((e) => e.toString()).toList() ?? const [],
      xpReward: (json['xp_reward'] as num?)?.toInt() ?? 50,
      difficulty: json['difficulty']?.toString() ?? 'medium',
    );
  }
}

class VaultOverviewModel {
  const VaultOverviewModel({
    required this.safetyScore,
    required this.activeAliases,
    required this.leakedAliases,
    required this.totalScamChecks,
    required this.guardiansCount,
    required this.xpPoints,
    required this.streakDays,
    this.activeHandshake,
  });

  final int safetyScore;
  final int activeAliases;
  final int leakedAliases;
  final int totalScamChecks;
  final int guardiansCount;
  final int xpPoints;
  final int streakDays;
  final HandshakeModel? activeHandshake;

  factory VaultOverviewModel.fromJson(Map<String, dynamic> json) => VaultOverviewModel(
        safetyScore: (json['safety_score'] as num?)?.toInt() ?? 85,
        activeAliases: (json['active_aliases'] as num?)?.toInt() ?? 0,
        leakedAliases: (json['leaked_aliases'] as num?)?.toInt() ?? 0,
        totalScamChecks: (json['total_scam_checks'] as num?)?.toInt() ?? 0,
        guardiansCount: (json['guardians_count'] as num?)?.toInt() ?? 0,
        xpPoints: (json['xp_points'] as num?)?.toInt() ?? 0,
        streakDays: (json['streak_days'] as num?)?.toInt() ?? 0,
        activeHandshake: json['active_handshake'] is Map
            ? HandshakeModel.fromJson(
                Map<String, dynamic>.from(json['active_handshake'] as Map),
              )
            : null,
      );
}
