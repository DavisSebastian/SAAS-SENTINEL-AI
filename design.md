# SaaS Sentinel AI — System Design

> An autonomous vendor risk intelligence platform powered by live web data.

---

## Design Principles

- **LLM explains risk, never invents it** — risk scores are computed deterministically; the LLM only generates human-readable explanations
- **Evidence chain over oracle output** — every alert traces back to specific signals and sources
- **Graded confidence over binary flags** — risk score, evidence confidence, and business impact are always kept separate
- **Human is the final decision-maker** — Sentinel recommends actions, never takes them

---

## System Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                          ENTERPRISE USER                             │
│                                                                     │
│   [Upload Vendor List]  [Review Dashboard]  [Receive Alerts]        │
└───────────────┬─────────────────────────────────────┬───────────────┘
                │                                     │
                ▼                                     ▼
┌──────────────────────────┐           ┌──────────────────────────────┐
│       FRONTEND           │           │     ALERT / BRIEFING         │
│   Next.js Dashboard      │◄──────────│     DELIVERY                 │
│                          │           │  email  slack  dashboard     │
│  vendor list             │           └──────────────────────────────┘
│  risk scorecards         │                          ▲
│  alert feed              │                          │
│  vendor briefings        │           ┌──────────────────────────────┐
└──────────┬───────────────┘           │       ALERT ENGINE           │
           │                           │                              │
           ▼                           │  risk × confidence           │
┌──────────────────────────────────────│  × business_impact           │
│              REST API                │  → Watch / Investigate /     │
│          (FastAPI / Python)          │    Mitigate / Escalate       │
└──┬──────────────┬───────────────┬────└──────────────────────────────┘
   │              │               │                  ▲
   ▼              ▼               ▼                  │
┌──────┐   ┌──────────┐   ┌─────────────┐  ┌────────────────────────┐
│Vendor│   │  Signal  │   │    Risk     │  │   BRIEFING GENERATOR   │
│Regis-│   │  Store   │   │   Engine   │──►│                        │
│ try  │   │          │   │             │  │  LLM reads scores +    │
└──────┘   └────▲─────┘   └──────▲──────┘  │  signals → narrative   │
                │                 │         └────────────────────────┘
                │                 │
┌───────────────────────────────────────────────────────────────────┐
│                     ORCHESTRATOR / SCHEDULER                       │
│                                                                   │
│   urgent (15 min) ──► status pages, security advisories          │
│   daily           ──► news, social, pricing                      │
│   weekly          ──► hiring, reviews, changelog                 │
└───────────────────────────────┬───────────────────────────────────┘
                                │
              ┌─────────────────┼──────────────────┐
              ▼                 ▼                  ▼
       ┌────────────┐   ┌────────────┐   ┌────────────────┐
       │  Security  │   │  Financial │   │  Operational   │
       │   Agent    │   │   Agent    │   │    Agent       │
       └─────┬──────┘   └─────┬──────┘   └──────┬─────────┘
             │                │                  │
             └────────────────┼──────────────────┘
                              ▼
              ┌─────────────────────────────────┐
              │           BRIGHT DATA           │
              │  live web  browser automation   │
              │  anti-bot  structured extract   │
              └─────────────────────────────────┘
```

---

## Core Data Model

### Vendor

```json
{
  "id": "uuid",
  "name": "Datadog",
  "category": "monitoring",
  "website": "https://datadoghq.com",
  "status_page_url": "https://status.datadoghq.com",
  "criticality": {
    "level": "critical",
    "source": "manual_override",
    "confidence": 0.98
  },
  "dependencies": ["vendor_id_1", "vendor_id_2"]
}
```

**Criticality source hierarchy** (higher wins):

| Priority | Source | When used |
|---|---|---|
| 1 (highest) | `manual_override` | User explicitly tagged the vendor |
| 2 | `observed_usage` | Inferred from SSO/OAuth/integration data |
| 3 (lowest) | `heuristic` | Defaulted from vendor category |

Default heuristics:

| Category | Default level |
|---|---|
| Authentication | Critical |
| Payments | Critical |
| Monitoring | High |
| CRM | High |
| Internal docs | Medium |
| Design tools | Low |

When heuristic vs. manual diverge significantly, the system surfaces a staleness warning.

---

### Signal (append-only, time-series)

```json
{
  "id": "uuid",
  "vendor_id": "uuid",
  "collected_at": "2024-01-15T10:23:00Z",
  "signal_type": "status_incident_increase",
  "risk_domain": "operational",
  "severity": 0.8,
  "confidence": 0.86,
  "evidence": "3 major incidents in last 30 days",
  "source_url": "https://status.datadoghq.com"
}
```

**Signal types by domain:**

| Domain | Signal types |
|---|---|
| operational | status_incident, unresolved_incident, outage_pattern |
| security | breach_disclosure, cve_exposure, security_advisory |
| financial | layoff_report, funding_drop, pricing_increase |
| sentiment | review_score_drop, complaint_spike, support_degradation |
| product | changelog_slowdown, github_activity_drop, eng_hiring_freeze |
| compliance | regulatory_violation, certification_lapse, legal_action |

---

### Risk Score (computed per vendor, time-series)

```json
{
  "id": "uuid",
  "vendor_id": "uuid",
  "computed_at": "2024-01-15T10:30:00Z",
  "domain_scores": {
    "operational": { "score": 82, "weight": 0.35 },
    "security":    { "score": 40, "weight": 0.25 },
    "financial":   { "score": 30, "weight": 0.15 },
    "sentiment":   { "score": 65, "weight": 0.10 },
    "product":     { "score": 55, "weight": 0.10 },
    "compliance":  { "score": 20, "weight": 0.05 }
  },
  "overall_score": 61,
  "confidence": 74,
  "trend": {
    "direction": "deteriorating",
    "velocity": "rapid",
    "window_days": 30
  }
}
```

**Overall score** = weighted sum of domain scores.

**Trend** = comparison of rolling 30-day window vs. prior 30-day window:
- delta > +10 → `deteriorating`
- delta < -10 → `improving`
- else → `stable`

Velocity derived from rate of change within the window.

---

### Alert

```json
{
  "id": "uuid",
  "vendor_id": "uuid",
  "created_at": "2024-01-15T10:31:00Z",
  "level": "investigate",
  "trigger": {
    "risk_score": 82,
    "confidence": 74,
    "business_impact": "critical"
  },
  "status": "open"
}
```

**Alert policy matrix:**

| Risk score | Confidence | Business impact | Alert level |
|---|---|---|---|
| High | Low | Any | Watch |
| High | Medium | Any | Investigate |
| High | High | Non-critical | Mitigate |
| High | High | Critical | Escalate |

Sentinel never recommends vendor replacement. Maximum recommended action is "prepare contingency and review SLA."

---

### Briefing

```json
{
  "id": "uuid",
  "vendor_id": "uuid",
  "risk_score_id": "uuid",
  "created_at": "2024-01-15T10:32:00Z",
  "content": "Reliability risk is HIGH (score: 82, deteriorating rapidly). Outage frequency has increased 3× in 30 days, two incidents remain unresolved, and SRE hiring has declined sharply. Confidence in this assessment is moderate (74). Recommended action: review SLA terms and prepare contingency plan.",
  "evidence_refs": ["signal_id_1", "signal_id_2", "signal_id_3"]
}
```

---

## Signal → Score Pipeline

```
Raw Web Content (Bright Data)
        │
        ▼
  ┌─────────────────────────────────────────────┐
  │  LLM EXTRACTION  (Claude Haiku)             │
  │                                             │
  │  Prompt: extract only what is explicitly    │
  │  stated. If ambiguous → null, not estimate. │
  │                                             │
  │  Output: structured Signal JSON             │
  └─────────────────────────────────────────────┘
        │
        ▼
  ┌─────────────────────────────────────────────┐
  │  DETERMINISTIC SCORING  (no LLM)            │
  │                                             │
  │  operational_score =                        │
  │    incident_frequency_score  × 0.35         │
  │  + unresolved_incidents_score × 0.25        │
  │  + customer_complaint_score  × 0.20         │
  │  + engineering_attrition_score × 0.20       │
  └─────────────────────────────────────────────┘
        │
        ▼
  ┌─────────────────────────────────────────────┐
  │  TRAJECTORY COMPUTATION  (math, no LLM)     │
  │                                             │
  │  compare rolling 30d vs. prior 30d          │
  │  → direction + velocity                     │
  └─────────────────────────────────────────────┘
        │
        ▼
  ┌─────────────────────────────────────────────┐
  │  ALERT POLICY  (rules, no LLM)              │
  │                                             │
  │  risk × confidence × business_impact        │
  │  → alert level                              │
  └─────────────────────────────────────────────┘
        │
        ▼
  ┌─────────────────────────────────────────────┐
  │  BRIEFING  (Claude Sonnet)                  │
  │                                             │
  │  Input: computed scores + signals           │
  │  Output: human-readable narrative           │
  │                                             │
  │  Constraint: explain scores, do not         │
  │  independently determine risk level.        │
  └─────────────────────────────────────────────┘
```

---

## Agent Architecture

Six specialized agents, each focused on a risk domain:

| Agent | Sources |
|---|---|
| Security | breach databases, CVE feeds, security news |
| Operational | status pages, incident reports |
| Financial | layoff trackers, funding news, pricing pages |
| Sentiment | G2, Capterra, Reddit, support forums |
| Product | changelogs, GitHub commit activity, engineering hiring |
| Compliance | regulatory announcements, certification pages, legal news |

Each agent follows the same execution loop:

```
receive job { vendor, source_urls, cadence_tier }
       │
       ▼
  Bright Data fetch
  (anti-bot, browser automation for dynamic pages)
       │
       ▼
  LLM extraction → structured Signal JSON
  (observe-only prompt: null over estimates)
       │
       ▼
  persist Signal to store
       │
       ▼
  trigger risk engine recalculation
```

---

## Scan Cadence

| Signal type | Cadence | Interval |
|---|---|---|
| Status page incidents | urgent | 15 min |
| Security advisories / breach news | urgent | 30–60 min |
| News / legal | daily | 24 hr |
| Social complaints | daily | 24 hr |
| Pricing pages | daily | 24 hr |
| Changelog / docs | weekly | 7 days |
| G2 / review score drift | weekly | 7 days |
| Hiring trends | weekly | 7 days |
| Executive departures | weekly | 7 days |
| Compliance pages | monthly | 30 days |

MVP uses three tiers: `urgent` / `daily` / `weekly`.

---

## Technology Stack

| Layer | Choice | Reason |
|---|---|---|
| Backend | Python + FastAPI | async-native, fast to build |
| Task queue | Celery + Redis | cadence scheduling, retries, visibility |
| Database | PostgreSQL | relational + time-series signal store |
| LLM — extraction | Claude Haiku | fast, cheap, structured output |
| LLM — briefing | Claude Sonnet | higher quality narrative generation |
| Web scraping | Bright Data | anti-bot, residential proxies, browser automation |
| Frontend | Next.js | dashboard + SSR |
| Deployment | Docker Compose | single-host, hackathon-ready |

---

## Feature Build Order

```
1. vendor-registry       foundation — everything reads vendor + criticality data
2. signal-extraction     core intelligence loop — Bright Data + LLM → Signal
3. risk-scoring          turns signals into decisions — scoring + trajectory
4. alert-policy          makes it actionable — graded alerts
5. vendor-briefing       makes it presentable — LLM narrative layer
```

Each feature is independently deployable and testable before the next begins.

---

## What Sentinel Does Not Do

- Replace procurement judgment — it surfaces intelligence, humans decide
- Recommend vendor replacement — maximum action is "prepare contingency"
- Invent risk — every score traces to explicit web evidence
- Monitor internal systems — Sentinel only reads public internet signals
