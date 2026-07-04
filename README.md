# HR Resume Screener MCP Server

A professional-grade Model Context Protocol (MCP) server for screening resumes against job requirements.

## Features

- **Resume Screening**: Screen a candidate's resume text against a list of required skills.
- **Validation**: Strict schema validation using `zod`.
- **Testing**: Includes `jest` tests.
- **Code Quality**: Enforced via `eslint` and `prettier`.

## Tools

### `screen_resume`
Screen a resume against job requirements.

**Arguments:**
- `resumeText` (string): The text content of the candidate's resume.
- `jobRequirements` (array of strings): A list of required skills or qualifications.

## Usage with Claude Desktop

Add this to your `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "hr-resume-screener": {
      "command": "node",
      "args": [
        "E:/Projects/nxm-project75-state/hr-resume-screener/index.js"
      ]
    }
  }
}
```

## Development

```bash
# Install dependencies
npm install

# Run tests
npm test

# Run linter
npm run lint

# Format code
npm run format
```
