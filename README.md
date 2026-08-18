# HR Resume Screener

<p align="center">
  <img src="https://img.shields.io/badge/version-2.0.0-blue.svg" alt="Version">
  <img src="https://img.shields.io/badge/license-MIT-green.svg" alt="License">
  <img src="https://img.shields.io/badge/node-20.x-brightgreen.svg" alt="Node.js">
  <img src="https://img.shields.io/badge/MCP-Server-orange.svg" alt="MCP">
  <img src="https://img.shields.io/badge/LLM-OpenAI-purple.svg" alt="LLM">
</p>

<p align="center">
  <b>AI-Powered Resume Screening and Candidate Matching</b><br>
  <i>LLM-driven resume-to-job matching with multi-dimension scoring, skills analysis, and hiring recommendations.</i>
</p>

---

## What It Does

HR Resume Screener is an MCP server that evaluates candidate resumes against job descriptions using LLM analysis. It scores candidates across five dimensions, identifies matched and missing skills, flags strengths and gaps, and generates tailored interview questions.

| Capability | Description |
|-----------|-------------|
| Skills Matching | Identifies matched and missing skills from resume vs job description |
| Multi-Dimension Scoring | Scores across Skills, Experience, Education, Domain Knowledge, and Culture Fit |
| Overall Score | Combined 0-100 score with recommendation: Strong Fit / Potential Fit / Poor Fit |
| Strictness Levels | Three modes: lenient (transferable skills), balanced, strict (exact matches) |
| Strengths and Gaps | Natural language descriptions of what the candidate excels at and lacks |
| Interview Questions | Generates suggested interview questions based on identified gaps |
| Batch Screening | Screen up to 50 candidates in one call with summary statistics |
| Reasoning | Detailed explanation of why the candidate scored what they did |

---

## Architecture

```
User / MCP Client
      |
      v
   MCP Server (stdio)
      |
      v
   Handler (handleToolCall) -- Zod validation
      |
      +-- screen_resume ---------> Screener (screenResume) -- OpenAI SDK / LiteLLM
      |                                |
      |                                +-- System prompt (5-dimension evaluation)
      |                                +-- Structured JSON output
      |                                +-- Matched/missing skills extraction
      |
      +-- screen_resume_batch ---> Loop over candidates
                                     +-- Summary statistics
```

The LLM evaluates resumes across 5 dimensions:
1. **Skills Match** -- direct overlap of required skills vs candidate skills
2. **Experience Level** -- years of experience, seniority, relevance
3. **Education and Certifications** -- required degrees, certifications
4. **Domain Knowledge** -- industry-specific expertise
5. **Soft Skills and Culture Fit** -- inferred from resume language

---

## Quick Start

### Prerequisites

- Node.js 18+
- An OpenAI API key (or LiteLLM proxy URL)

### Installation

```bash
git clone https://github.com/your-org/hr-resume-screener.git
cd hr-resume-screener
npm install
cp .env.example .env
```

### Run the Server

```bash
node index.js
```

---

## MCP Tools

### `screen_resume`

Screen a single candidate's resume against a job description.

**Input:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `resumeText` | string | Yes | Full text of the candidate's resume (min 50 chars) |
| `jobDescription` | string | Yes | Full text of the job description (min 50 chars) |
| `jobTitle` | string | No | Target job title |
| `companyName` | string | No | Hiring company name |
| `candidateName` | string | No | Candidate name for identification |
| `strictness` | enum | No | `lenient`, `balanced` (default), or `strict` |

**Output:**

```json
{
  "overallScore": 82,
  "recommendation": "Strong Fit",
  "matchedSkills": ["React", "Node.js", "TypeScript", "AWS", "Docker"],
  "missingSkills": ["GCP"],
  "experienceScore": 75,
  "skillsScore": 85,
  "educationScore": 90,
  "strengths": ["Strong full-stack experience", "Cloud infrastructure"],
  "gaps": ["No GCP experience mentioned"],
  "reasoning": "Candidate has strong alignment with key requirements...",
  "interviewQuestions": ["Describe a challenging microservice you designed"],
  "candidateName": "John Doe",
  "jobTitle": "Senior Full-Stack Engineer",
  "screenedAt": "2026-08-15T10:30:00Z"
}
```

### `screen_resume_batch`

Screen up to 50 candidates in a single call.

**Input:**

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `candidates` | array | Yes | Array of candidate objects (each with resumeText, jobDescription) |
| `batchId` | string | No | Optional batch identifier |

**Output:**

```json
{
  "batchId": "batch_1712345678901",
  "totalCandidates": 10,
  "strongFit": 3,
  "potentialFit": 4,
  "poorFit": 3,
  "results": [ "per-candidate results" ]
}
```

---

## Strictness Levels

| Level | Description |
|-------|-------------|
| `lenient` | Considers transferable skills and adjacent experience |
| `balanced` | Standard matching with reasonable flexibility (default) |
| `strict` | Requires explicit keyword matches and directly relevant experience |

---

## Configuration

| Env Variable | Required | Default | Description |
|-------------|----------|---------|-------------|
| `OPENAI_API_KEY` | Yes* | -- | OpenAI API key |
| `LITELLM_BASE_URL` | No | -- | LiteLLM proxy URL |
| `LITELLM_API_KEY` | No* | -- | LiteLLM API key |
| `LLM_MODEL` | No | `gpt-4o-mini` | Model name |

---

## Docker

```bash
docker build -t hr-resume-screener:latest .
docker run -d -p 3000:3000 -e OPENAI_API_KEY=sk-... hr-resume-screener:latest
```

---

## Testing

```bash
npm test
```

---

## Development

| Command | Description |
|---------|-------------|
| `npm start` | Start the MCP server |
| `npm test` | Run test suite |
| `npm run lint` | Lint with ESLint |
| `npm run format` | Format with Prettier |

---

## License

MIT
