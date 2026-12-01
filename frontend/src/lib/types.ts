// Mirrors the FastAPI schemas in backend/app/schemas.

export type ItemType =
  | "news" | "model_release" | "tool" | "research" | "github_repo" | "github_issue"
  | "bug" | "vulnerability" | "incident" | "devops";
export type Severity = "critical" | "high" | "medium" | "low" | "info" | "unknown";
export type VerificationStatus = "official" | "verified" | "unverified" | "disputed";
export type SortOrder = "latest" | "importance" | "relevance";
export type Role = "admin" | "analyst" | "user";

export interface SourceBrief {
  id: string;
  slug: string;
  name: string;
  source_type: string;
  is_official: boolean;
  reliability: number;
}

export interface Category {
  id: number;
  slug: string;
  name: string;
}

export interface AISummary {
  short: string;
  provider: string;
  model: string;
  generated_at: string;
}

export interface Article {
  id: string;
  item_type: ItemType;
  title: string;
  description: string | null;
  url: string;
  author: string | null;
  published_at: string | null;
  collected_at: string;
  verification_status: VerificationStatus;
  severity: Severity | null;
  severity_basis: string | null;
  importance_score: number | null;
  tags: string[];
  source: SourceBrief;
  categories: Category[];
  duplicate_of_id: string | null;
  is_bookmarked: boolean;
  is_read: boolean;
  ai_summary: AISummary | null;
}

export interface Page<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface CountByKey {
  key: string;
  count: number;
}

export interface DashboardSummary {
  total_articles: number;
  articles_last_24h: number;
  model_releases_7d: number;
  new_github_issues_7d: number;
  critical_vulnerabilities_7d: number;
  known_exploited_7d: number;
  active_incidents: number;
  sources_enabled: number;
  sources_failing: number;
  by_item_type: CountByKey[];
  by_category: CountByKey[];
  by_severity: CountByKey[];
  trending_tags: CountByKey[];
  activity_14d: { day: string; count: number }[];
  latest: Article[];
  latest_ai: Article[];
  top_security: Article[];
  recent_failures: Article[];
}

export interface User {
  id: string;
  email: string;
  full_name: string | null;
  is_active: boolean;
  role: Role;
  created_at: string;
  last_login_at: string | null;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in: number;
}

export interface Bookmark {
  id: string;
  note: string | null;
  created_at: string;
  article: Article;
}

export type NotificationKind = "critical_alert" | "model_release" | "vulnerability" | "bug" | "incident" | "briefing" | "system" | "watchlist";

export interface Notification {
  id: string;
  kind: NotificationKind;
  severity: Severity;
  title: string;
  body: string | null;
  article_id: string | null;
  link: string | null;
  created_at: string;
  read_at: string | null;
}

export interface UnreadCount {
  unread: number;
  by_kind: Partial<Record<NotificationKind, number>>;
}

export type FollowType = "technology" | "repository" | "provider";

export type BriefingFrequency = "daily" | "weekdays" | "weekly" | "off";

export interface Preferences {
  interests: string[];
  followed_technologies: string[];
  followed_repositories: string[];
  followed_providers: string[];
  min_notification_severity: Severity;
  briefing_frequency: BriefingFrequency;
  briefing_hour: number;
  briefing_weekday: number;
  timezone: string;
  theme: string;
  alert_settings: AlertSettings;
}

export interface BriefingSectionItem {
  article_id?: string | null;
  title: string;
  url?: string | null;
  summary?: string | null;
  source?: string;
  importance?: number | null;
  personal_score?: number;
  why_for_you?: string[];
  summary_is_ai?: boolean;
  severity?: string | null;
  severity_basis?: string | null;
  item_type?: string;
  published_at?: string | null;
  // vulnerabilities
  cve_id?: string;
  cvss?: number | null;
  known_exploited?: boolean;
  // incidents
  provider?: string;
  state?: "current" | "historical" | "unverified";
  status?: string;
  last_verified_at?: string;
  // changes / learning
  kind?: "count" | "resolved" | "exploited" | "followed";
}

export interface BriefingMeta {
  interests: string[];
  followed_count: number;
  frequency: BriefingFrequency;
  timezone: string;
  previous_briefing_date: string | null;
}

export interface Briefing {
  id: string;
  user_id: string | null;
  briefing_date: string;
  period_start: string;
  period_end: string;
  executive_summary: string | null;
  sections: Record<string, BriefingSectionItem[] | string | BriefingMeta>;
  cited_article_ids: string[];
  llm_provider: string | null;
  llm_model: string | null;
  generated_at: string;
}

export interface BriefingListItem {
  id: string;
  briefing_date: string;
  executive_summary: string | null;
  generated_at: string;
  personalized: boolean;
}

export interface ArticleFilters {
  q?: string;
  item_type?: ItemType[];
  category?: string[];
  source?: string[];
  severity?: Severity[];
  min_importance?: number;
  date_from?: string;
  date_to?: string;
  sort?: SortOrder;
  page?: number;
  page_size?: number;
}

// ---- Typed intelligence modules (Phase 3) ----

export type IncidentStatus = "investigating" | "identified" | "monitoring" | "resolved" | "unknown";

export interface Incident {
  id: string;
  provider: string;
  external_id: string;
  title: string;
  affected_services: string[];
  regions: string[];
  status: IncidentStatus;
  impact: string | null;
  started_at: string | null;
  resolved_at: string | null;
  status_page_url: string;
  last_verified_at: string;
  article_id: string | null;
  is_active: boolean;
  status_is_stale: boolean;
}

export interface SecurityStats {
  total: number;
  by_severity: Record<string, number>;
  known_exploited: number;
  published_last_7d: number;
  critical_last_7d: number;
}

export interface GitHubRepository {
  id: string;
  full_name: string;
  description: string | null;
  html_url: string;
  language: string | null;
  topics: string[];
  stars: number;
  forks: number;
  open_issues: number;
  stars_delta_7d: number | null;
  latest_release: string | null;
  latest_release_at: string | null;
  pushed_at: string | null;
  tracked: boolean;
  updated_at: string;
}

export interface ModelRelease {
  id: string;
  version: string | null;
  released_at: string | null;
  context_window: number | null;
  notes: string | null;
  source_url: string;
  article_id: string | null;
}

export interface AIModel {
  id: string;
  provider: string;
  name: string;
  family: string | null;
  modality: string[];
  is_open_weights: boolean | null;
  homepage_url: string | null;
  created_at: string;
  updated_at: string;
  latest_release: ModelRelease | null;
  release_count: number;
}

export interface SearchHit {
  article: Article;
  rank: number;
  snippet: string | null;
}

export interface SearchResponse {
  query: string;
  mode: "keyword" | "semantic" | "hybrid";
  items: SearchHit[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

// ---- Ingestion (Phase 4) ----
export type SourceHealth = "disabled" | "never_run" | "healthy" | "degraded" | "failing" | "stale";
export type JobStatus = "pending" | "running" | "succeeded" | "failed" | "partial";

export interface CollectionJob {
  id: string;
  source_id: string;
  status: JobStatus;
  trigger: string;
  started_at: string;
  finished_at: string | null;
  duration_seconds: number | null;
  items_fetched: number;
  items_created: number;
  items_updated: number;
  items_skipped: number;
  attempt: number;
  error: string | null;
  errors: { stage?: string; error?: string; ref?: string | null }[];
  source?: { id: string; slug: string; name: string } | null;
  celery_task_id?: string | null;
}

export interface SourceStatus {
  id: string;
  slug: string;
  name: string;
  connector: string;
  source_type: string;
  url: string;
  enabled: boolean;
  is_official: boolean;
  poll_interval_minutes: number;
  health: SourceHealth;
  health_reason: string;
  consecutive_failures: number;
  last_success_at: string | null;
  last_error_at: string | null;
  last_error: string | null;
  last_job: CollectionJob | null;
  next_run_at: string | null;
  items_total: number;
  items_24h: number;
}

export interface IngestionOverview {
  generated_at: string;
  totals: { sources: number; enabled: number; items: number; items_24h: number };
  by_health: Partial<Record<SourceHealth, number>>;
  sources: SourceStatus[];
  recent_failures: CollectionJob[];
}

// ---- AI engine (Phase 5) ----
export interface ImportanceFactor {
  name: string;
  value: number;
  weight: number;
  contribution: number;
  reason: string;
}

export interface ImportanceBreakdown {
  score: number;
  label: string;
  version: string;
  factors: ImportanceFactor[];
  excluded: string[];
  personal_score: number | null;
  personal_reasons: string[];
}

export interface AISummaryFull {
  short_summary: string;
  detailed_explanation: string;
  what_happened: string;
  why_it_matters: string;
  who_is_affected: string;
  technical_impact: { level: string; description: string };
  recommended_actions: string[];
  related_technologies: string[];
  learning_resources: { title: string; url: string | null; source: string }[];
  source_references: string[];
  unsupported_claims_removed: string[];
  actions_removed: string[];
}

export interface ArticleAnalysis {
  article_id: string;
  ai_generated_notice: string;
  summary: AISummaryFull | null;
  summary_status: { status: "ready" | "pending" | "failed" | "disabled"; provider: string | null; model: string | null; generated_at: string | null; error: string | null };
  importance: ImportanceBreakdown | null;
  language: string | null;
  keywords: string[];
  entities: { type: string; value: string }[];
  changes: ReleaseChanges | null;
}

/** Release-to-release comparison, extracted from both sources (rule-based, never generated). */
export interface ReleaseRef {
  article_id: string | null;
  title: string;
  url: string;
  version: string | null;
  published_at: string | null;
}
export interface ReleaseChanges {
  current: ReleaseRef;
  previous: ReleaseRef;
  version_change: { from: string; to: string; bump: "major" | "minor" | "patch" | "none" | null };
  license: {
    status: string;
    current: { value: string; basis: string | null };
    previous: { value: string; basis: string | null };
  };
  benchmarks: {
    name: string;
    current: number | string;
    previous: number | string;
    delta: number | null;
    status: string;
    quotes: { current: string | null; previous: string | null };
  }[];
  benchmarks_status: string;
  changelog: { status: string; source: "current"; sections: { heading: string; kind: string; items: string[] }[] };
  citations: { current: string; previous: string };
  method: string;
}

export interface RecommendedItem {
  article: Article;
  reasons: string[];
  score: number;
}
export interface Recommendations {
  items: RecommendedItem[];
  resources: { title: string; url: string; reason: string }[];
  signals: { followed: string[]; interests: string[]; read: number; bookmarked: number };
  note: string | null;
  method: string;
}
export interface Lesson {
  id: string;
  position: number;
  title: string;
  explanation: string;
  key_points: string[];
  why_it_matters: string;
  try_it: string | null;
  topics: string[];
  resources: { title: string; url: string; source: string }[];
  source: { article_id: string; title: string; url: string; source: string };
  personal_reason: string | null;
  unsupported_claims_removed: string[];
  provider: string;
  model: string;
  created_at: string;
}
export interface Lessons {
  lesson_date: string;
  status: "ready" | "empty" | "disabled";
  lessons: Lesson[];
  ai_generated_notice: string;
}

export interface SearchCapabilities {
  keyword: boolean;
  semantic: boolean;
  hybrid: boolean;
  ask: boolean;
  ask_mode: "generative" | "sources-only";
  embedded_items: number;
  total_items: number;
}

export interface AskCitation {
  n: number;
  article_id: string;
  title: string;
  url: string;
  source: string;
  item_type: ItemType;
  published_at: string | null;
  importance: number | null;
  relevance: Record<string, number>;
  ai_summary: string | null;
}

export interface AskResponse {
  question: string;
  answer: string | null;
  insufficient: boolean;
  reason: string | null;
  citations: AskCitation[];
  sources: AskCitation[];
  unsupported_claims_removed: string[];
  retrieval: { mode: string; item_types: string[]; date_from: string | null; terms: string[]; term_coverage?: number };
  generated_by: { provider: string; model: string } | null;
  confidence: string | null;
}

export interface AIStatus {
  llm_provider: string | null;
  llm_model: string | null;
  embedding_provider: string | null;
  embedding_model: string | null;
  problems: string[];
  items_total: number;
  items_with_rules_analysis: number;
  items_with_ai_summary: number;
  items_with_embedding: number;
  failed_analyses: number;
  tokens_today: number;
  cost_today_usd: number | null;
  calls_today: number;
  errors_today: number;
}

// ---- Bugs & Failures Radar (Phase 6) ----
export type BugResolution = "fixed" | "completed" | "not_planned" | "duplicate" | "unknown";

export interface SoftwareBug {
  id: string;
  article_id: string | null;
  title: string;
  project: string;
  kind: "bug" | "regression" | "performance" | "compatibility" | "security" | "other";
  severity: Severity;
  severity_basis: string | null;
  status: "open" | "closed";
  resolution: BugResolution | null;
  affected_versions: string[];
  fixed_in_version: string | null;
  fix_url: string | null;
  fix_merged_at: string | null;
  source_url: string;
  issue_number: number | null;
  repository: string | null;
  labels: string[];
  opened_at: string | null;
  source_updated_at: string | null;
  last_verified_at: string | null;
}

export interface Vulnerability {
  id: string;
  article_id: string | null;
  cve_id: string;
  description: string | null;
  cvss_score: number | null;
  cvss_version: string | null;
  cvss_vector: string | null;
  severity: Severity;
  cwe_ids: string[];
  affected_products: { vendor?: string; product?: string; ecosystem?: string; vulnerable_range?: string; patched?: string; version?: string }[];
  known_exploited: boolean;
  kev_date_added: string | null;
  kev_due_date: string | null;
  patch_available: boolean | null;
  remediation: string | null;
  references: { url: string; source?: string; tags?: string[] }[];
  published_at: string | null;
  last_modified_at: string | null;
  last_verified_at: string | null;
}

export interface RadarIncident extends Incident {
  state: "current" | "historical" | "unverified";
  categories: string[];
  duration_minutes: number | null;
}

export interface RadarSummary {
  generated_at: string;
  window_days: number;
  critical_bugs: SoftwareBug[];
  new_vulnerabilities: Vulnerability[];
  newly_exploited: Vulnerability[];
  active_incidents: RadarIncident[];
  resolved_incidents: RadarIncident[];
  unverified_incidents: number;
  severity_chart: CountByKey[];
  most_affected: { name: string; vulnerabilities: number; bugs: number; incidents: number; total: number }[];
  incident_history: { day: string; total: number; by_provider: Record<string, number> }[];
  weekly: { week_start: string; incidents: number; outage_minutes: number; critical_high_cves: number; kev_added: number; bugs_reported: number; bugs_fixed: number }[];
}

export interface AlertSettings {
  critical_cves: boolean;
  exploited: boolean;
  critical_bugs: boolean;
  outages: boolean;
  watched_tech: boolean;
  min_cvss: number | null;
  outage_min_impact: "minor" | "major" | "critical";
  outage_providers: string[];
  bug_projects: string[];
  model_releases: boolean;
  model_providers: string[];
  briefing_ready: boolean;
  watchlist: boolean;
  weekly_report: boolean;
  weekly_report_email: boolean;
}

// ---- Administration ----
export type HealthStatus = "ok" | "degraded" | "down";

export interface HealthCheck {
  name: string;
  status: HealthStatus;
  detail: string | null;
  latency_ms: number | null;
  data: Record<string, unknown>;
}

export interface SystemHealth {
  status: HealthStatus;
  environment: string;
  version: string;
  started_at: string;
  checked_at: string;
  checks: HealthCheck[];
}

export interface DayValue {
  day: string;
  value: number;
}

export interface AIUsageRow {
  provider: string;
  model: string;
  purpose: string;
  calls: number;
  errors: number;
  input_tokens: number;
  output_tokens: number;
  cost_usd: number | null;
}

export interface UsageStats {
  window_days: number;
  generated_at: string;
  users_total: number;
  users_active: number;
  users_by_role: Partial<Record<Role, number>>;
  users_new: number;
  users_logged_in_7d: number;
  signups_by_day: DayValue[];
  articles_total: number;
  articles_by_day: DayValue[];
  articles_by_type: Record<string, number>;
  bookmarks_total: number;
  notifications_by_day: DayValue[];
  notifications_by_kind: Record<string, number>;
  notifications_read_ratio: number | null;
  briefings_by_day: DayValue[];
  ai_by_day: { day: string; calls: number; errors: number; tokens: number; cost_usd: number | null }[];
  ai_by_model: AIUsageRow[];
  ai_tokens_total: number;
  ai_cost_total_usd: number | null;
  ai_daily_token_budget: number | null;
}

export interface AIConfig {
  llm_provider: string;
  llm_model: string | null;
  embedding_provider: string;
  embedding_model: string | null;
  embedding_dim: number;
  openai_base_url: string;
  anthropic_api_url: string;
  ollama_base_url: string;
  openai_api_key_set: boolean;
  anthropic_api_key_set: boolean;
  llm_timeout_seconds: number;
  llm_max_output_tokens: number;
  llm_temperature: number;
  llm_price_input_per_mtok: number | null;
  llm_price_output_per_mtok: number | null;
  ai_batch_size: number;
  ai_daily_token_budget: number | null;
}

export interface AdminUser {
  id: string;
  email: string;
  full_name: string | null;
  is_active: boolean;
  role: Role;
  created_at: string;
  last_login_at: string | null;
  updated_at: string;
}

export interface RoleInfo {
  id: number;
  name: Role;
  description: string | null;
  user_count: number;
}

export interface AuditLogEntry {
  id: string;
  actor_id: string | null;
  actor_email: string | null;
  action: string;
  target_type: string | null;
  target_id: string | null;
  details: Record<string, unknown>;
  ip_address: string | null;
  created_at: string;
}

export interface AdminSource {
  id: string;
  slug: string;
  name: string;
  source_type: string;
  connector: string;
  url: string;
  homepage_url: string | null;
  default_item_type: ItemType;
  is_official: boolean;
  reliability: number;
  enabled: boolean;
  poll_interval_minutes: number;
  config: Record<string, unknown>;
  last_success_at: string | null;
  last_error_at: string | null;
  last_error: string | null;
  consecutive_failures: number;
  created_at: string;
}

export interface ConnectorInfo {
  key: string;
  description: string;
  config_schema: Record<string, unknown>;
}

// ---- Watchlist ----
export interface WatchRelease {
  article_id: string;
  title: string;
  url: string;
  version: string | null;
  published_at: string | null;
  source: string;
}

export interface WatchEntry {
  term: string;
  kind: "technology" | "provider" | "repository";
  total: number;
  new_this_week: number;
  latest_release: WatchRelease | null;
  open_critical_bugs: number | null;
  vulnerabilities: number;
  items: Article[];
}

export interface Watchlist {
  entries: WatchEntry[];
  window_days: number;
  note: string | null;
  method: string;
}

// ---- Bug intelligence ----
export interface BugFact {
  text: string;
  citation: number;
}

export interface BugSection {
  status: "documented" | "insufficient";
  text: string | null;
  text_is_ai: boolean;
  citations: number[];
  facts: BugFact[];
}

export interface BugSource {
  n: number;
  kind: string;
  title: string;
  url: string;
  published_at: string | null;
}

export interface BugIntelligence {
  subject: { kind: string; id: string; title: string; article_id: string; url: string };
  status: "ready" | "facts_only";
  sections: { cause: BugSection; impact: BugSection; affected_versions: BugSection; fixes: BugSection };
  sources: BugSource[];
  unsupported_claims_removed: string[];
  ai_generated: boolean;
  provider: string | null;
  model: string | null;
  generated_at: string;
  llm_available: boolean;
}

// ---- Model comparison ----
export interface SourcedFact {
  value: string;
  source_url: string;
  date: string | null;
  basis: string | null;
}

export interface BenchmarkCell {
  value: number;
  quote: string;
  version: string | null;
  source_url: string;
  source_title: string;
  source: string;
  date: string | null;
}

export interface ComparedModel {
  id: string;
  name: string;
  provider: string;
  family: string | null;
  homepage_url: string | null;
  is_open_weights: boolean | null;
  latest_release: SourcedFact | null;
  context_window: SourcedFact | null;
  license: SourcedFact | null;
  releases_considered: number;
  benchmarks_reported: number;
}

export interface ModelComparison {
  models: ComparedModel[];
  benchmarks: { name: string; reported_by: number; cells: Record<string, BenchmarkCell | null> }[];
  note: string | null;
  method: string;
}

// ---- Weekly report ----
export interface WeeklyReportItem {
  id: string;
  week_start: string;
  week_end: string;
  generated_at: string;
  emailed_at: string | null;
  items: number;
  days_covered: number;
  pdf_url: string;
}

// ---- Skills radar ----
export type SkillKind = "mcp_server" | "plugin" | "skill";

export interface InstallStep {
  label: string;
  command: string | null;
  notes: string[];
}

export interface Skill {
  id: string;
  kind: SkillKind;
  name: string;
  title: string | null;
  description: string | null;
  version: string | null;
  publisher: string | null;
  category: string | null;
  status: string;
  source: { slug: string; name: string };
  listing_url: string;
  homepage_url: string | null;
  repository_url: string | null;
  install: InstallStep[];
  stack_tags: string[];
  published_at: string | null;
  source_updated_at: string | null;
  first_seen_at: string;
  initial: boolean;
  /** First seen in the last 7 days and not part of the source's first collection. */
  is_new: boolean;
  explained_at: string | null;
}

export interface SkillFacets {
  llm_available: boolean;
  kinds: { value: SkillKind; count: number }[];
  stack: { value: string; count: number }[];
  sources: { slug: string; name: string; entries: number; last_success_at: string | null; last_error: string | null }[];
  new_last_7_days: number;
}

export interface ExplanationPart {
  text: string;
  insufficient: boolean;
  citations: number[];
  /** The model gave no citation: the text was matched to the sources that contain its words. */
  citations_matched?: boolean;
  /** Why the section is insufficient. */
  reason?: string | null;
}

export interface SkillExplanation {
  status: "none" | "ready" | "insufficient" | "failed";
  error?: string | null;
  sections: { what_it_does: ExplanationPart; use_cases: ExplanationPart; how_to_try: ExplanationPart; cautions: ExplanationPart } | null;
  sources: { n: number; kind: "listing" | "readme"; title: string; url: string | null }[];
  unsupported_claims_removed: string[];
  ai_generated: boolean;
  provider: string | null;
  model: string | null;
  generated_at: string | null;
  listing_version: string | null;
  llm_available: boolean;
}

// ---- AI API security ----
export interface AISecurityTag {
  id: string;
  label: string;
  /** Why it matched: an affected package or product, a CWE, or a phrase in the description. */
  why: string;
  /** "description" is a mention only: the CVE may be about another product. */
  match: "package" | "product" | "cwe" | "description";
}

export interface AISecurityVuln {
  id: string;
  article_id: string | null;
  cve_id: string;
  description: string | null;
  cvss_score: number | null;
  cvss_version: string | null;
  severity: Severity;
  cwe_ids: string[];
  known_exploited: boolean;
  kev_due_date: string | null;
  patch_available: boolean | null;
  remediation: string | null;
  published_at: string | null;
  last_modified_at: string | null;
  nvd_url: string;
  references: { url: string; source?: string; tags?: string[] }[];
  components: AISecurityTag[];
  attack_types: AISecurityTag[];
  affected: { name: string; vulnerable: string | null; patched: string | null; source: string }[];
}

export interface AISecurityFacetCount {
  id: string;
  label: string;
  count: number;
}

export interface AISecurityFacets {
  total: number;
  known_exploited: number;
  critical_or_high: number;
  new_last_30_days: number;
  pending_classification: number;
  components: AISecurityFacetCount[];
  attack_types: AISecurityFacetCount[];
}

export interface AISecurityGuidance {
  id: string;
  title: string;
  url: string;
  steps: string[];
}

export interface AISecurityGuide {
  source: string;
  general: string[];
  guidance: AISecurityGuidance[];
  attack_types: { id: string; label: string; summary: string; cwes: string[]; guidance: string[] }[];
  components: { id: string; label: string; group: string }[];
}
