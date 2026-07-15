# HR Resume Screener

**LLM-powered resume screening MCP server** — AI-driven resume-to-job matching with skills analysis, experience scoring, education assessment, and hiring recommendations. Screens single candidates or batches of up to 50 candidates.

Sellable as a standalone MCP agent or integrated into HR/ATS workflows on [nxm.io](https://nxm.io). Supports OpenAI and any LLM backend via LiteLLM proxy.

---

## What It Does

| Capability | Description |
|-----------|-------------|
| Skills Matching | Identifies matched and missing skills from resume vs job description |
| Multi-Dimension Scoring | Scores across Skills, Experience, and Education (each 0-100) |
| Overall Score | Combined 0-100 score with recommendation: Strong Fit / Potential Fit / Poor Fit |
| Strictness Levels | Three modes: lenient (transferable skills), balanced, strict (exact keyword matches) |
| Strengths & Gaps | Natural language descriptions of what the candidate excels at and lacks |
| Interview Questions | Generates suggested interview questions based on gaps |
| Batch Screening | Screen up to 50 candidates in one call with summary statistics |
| Reasoning | Detailed explanation of why the candidate scored what they did |

---

## Architecture

```
User/MCP Client
      |
      v
   MCP Server (stdio)
      |
      v
   Handler (handleToolCall) ── Zod validation
      |
      +── screen_resume ──────── Screener (screenResume) ── OpenAI SDK / LiteLLM
      +── screen_resume_batch ── Batch loop over candidates
```

The LLM evaluates resumes across 5 dimensions:
1. **Skills Match** — direct overlap of required skills vs candidate skills
2. **Experience Level** — years of experience, seniority, relevance
3. **Education & Certifications** — required degrees, certifications
4. **Domain Knowledge** — industry-specific expertise
5. **Soft Skills & Culture Fit** — inferred from resume language

---

## Tools

### 1. `screen_resume`

Screen a single candidate's resume against a job description.

**Input:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `resumeText` | string | yes | Full text of the candidate's resume (min 50 chars) |
| `jobDescription` | string | yes | Full text of the job description (min 50 chars) |
| `jobTitle` | string | no | Target job title |
| `companyName` | string | no | Hiring company name |
| `candidateName` | string | no | Candidate name for identification |
| `strictness` | enum | no | `lenient`, `balanced` (default), or `strict` |

**Output:**

```json
{
  "overallScore": 82,
  "recommendation": "Strong Fit",
  "matchedSkills": ["React", "Node.js", "TypeScript", "AWS", "Docker", "PostgreSQL"],
  "missingSkills": ["GCP"],
  "experienceScore": 75,
  "skillsScore": 85,
  "educationScore": 90,
  "strengths": ["Strong full-stack experience", "Team leadership", "Cloud infrastructure"],
  "gaps": ["No GCP experience mentioned"],
  "reasoning": "Candidate has strong alignment with all key requirements for the Senior Full-Stack Engineer role...",
  "interviewQuestions": ["Describe a challenging microservice you designed"],
  "candidateName": "John Doe",
  "jobTitle": "Senior Full-Stack Engineer",
  "companyName": "Acme Corp",
  "screenedAt": "2026-07-15T10:30:00Z"
}
```

### 2. `screen_resume_batch`

Screen up to 50 candidates in a single call.

**Output:**

```json
{
  "batchId": "batch_1712345678901",
  "totalCandidates": 10,
  "strongFit": 3,
  "potentialFit": 4,
  "poorFit": 3,
  "results": [ /* per-candidate results */ ]
}
```

---

## Installation

### Prerequisites

- Node.js 18+
- An OpenAI API key (or LiteLLM proxy URL)

### Setup

```bash
git clone https://github.com/amanhammadK/hr-resume-screener.git
cd hr-resume-screener
npm install
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY
npm start
```

---

## Configuration

| Env Variable | Required | Default | Description |
|-------------|----------|---------|-------------|
| `OPENAI_API_KEY` | Yes* | — | OpenAI API key |
| `LITELLM_BASE_URL` | No | — | LiteLLM proxy URL |
| `LITELLM_API_KEY` | No* | — | LiteLLM API key |
| `LLM_MODEL` | No | `gpt-4o-mini` | Model name |

---

## Strictness Levels

| Level | Description |
|-------|-------------|
| `lenient` | Considers transferable skills and adjacent experience |
| `balanced` | Standard matching with reasonable flexibility (default) |
| `strict` | Requires explicit keyword matches and directly relevant experience |

---

## Use Cases

- **HR departments** — Pre-screen high-volume applications
- **Recruitment agencies** — Quickly match candidates to roles
- **Startups** — Screen applicants without dedicated recruiters
- **ATS platforms** — Add AI-powered screening to existing workflows
- **Internal mobility** — Match existing employees to open roles

---

## Pricing

Suggested marketplace price: **$45 - $100** (one-time or subscription via nxm.io)

---

## License

MIT
