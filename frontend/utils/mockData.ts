export type SecurityLevel = "SAFE" | "WARNING" | "UNDER ATTACK";
export type SecurityLevelState = SecurityLevel | "UNKNOWN";

export interface SecurityOverview {
  level: SecurityLevelState;
  threatsBlockedToday: number | null;
  suspiciousActivity: string | null;
  firewallStatus: string | null;
  lastScan: string | null;
  activitySeries: Array<{ time: string; blocked: number }>;
}

export interface ThreatEntry {
  id: string;
  ip: string;
  description: string;
  action: string;
  timestamp: string;
}

export interface AlertItem {
  id: string;
  riskDetected: string;
  whyItMatters: string;
  suggestedFix: string;
  severity: "warning" | "high";
}

export interface BlockedIPEntry {
  id: string;
  ip: string;
  reasonBlocked: string;
  timeDetected: string;
  status: "Blocked" | "Reviewing";
}

export interface ReportsSummaryData {
  threatsBlockedToday: number | null;
  mostCommonAttackType: string | null;
  riskLevelIndicator: "Low" | "Medium" | "High" | null;
  protectionStatus: string | null;
  weeklyTrend: Array<{ day: string; blocked: number }>;
}

export const securityOverviewSeed: SecurityOverview = {
  level: "UNKNOWN",
  threatsBlockedToday: null,
  suspiciousActivity: null,
  firewallStatus: null,
  lastScan: null,
  activitySeries: []
};

export const threatFeedSeed: ThreatEntry[] = [];

export const alertsSeed: AlertItem[] = [];

export const blockedIPsSeed: BlockedIPEntry[] = [];

export const reportSummarySeed: ReportsSummaryData = {
  threatsBlockedToday: null,
  mostCommonAttackType: null,
  riskLevelIndicator: null,
  protectionStatus: null,
  weeklyTrend: []
};

export const chatbotSuggestions = [
  "Explain latest alert",
  "Show blocked attackers",
  "How can I improve security?",
  "Run system scan"
] as const;

export const skillCards = [
  {
    title: "Incident Summary",
    description: "Auto-summarize security events in plain business language."
  },
  {
    title: "Password Health",
    description: "Highlight weak account protection and suggest safer settings."
  },
  {
    title: "Access Audit",
    description: "Review who can reach sensitive systems and where to tighten access."
  },
  {
    title: "Patch Guidance",
    description: "Recommend what to update first to reduce business risk quickly."
  }
] as const;
