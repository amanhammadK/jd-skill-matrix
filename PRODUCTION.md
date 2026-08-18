# hr-resume-screener

AI agent for resume screening and candidate evaluation

## Quick Start

```bash
npm install
cp .env.example .env
# Edit .env with your credentials
npm run dev
```

## Environment Variables

| Variable | Required |
|----------|----------|
| `OPENAI_API_KEY` | Required |

Copy `.env.example` to `.env` and fill in values.


## Tools

- **screen_resume** — Screen a resume against job requirements
- **batch_screen** — Screen multiple resumes at once

## Docker

```bash
docker build -t hr-resume-screener .
docker run -p 8080:8080 --env-file .env hr-resume-screener
```

## Health Check

```bash
curl http://localhost:8080/health
```

## API

Connect via MCP protocol:
- **SSE endpoint:** `http://localhost:8080/sse`
- **Message endpoint:** `http://localhost:8080/message`

## License

MIT
