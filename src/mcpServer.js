import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { CallToolRequestSchema, ListToolsRequestSchema } from "@modelcontextprotocol/sdk/types.js";
import { screenResumeSchema, batchScreenResumeSchema } from "./schemas.js";
import { screenResume, batchScreenResume } from "./screener.js";

export const SERVER_NAME = "hr-resume-screener";
export const SERVER_VERSION = "2.0.0";

export const TOOL_DEFINITIONS = [
    {
        name: "screen_resume",
        description: "Screen a single candidate resume against a job description using AI. Returns overall score (0-100), recommendation, matched/missing skills, dimension scores, strengths/gaps, and suggested interview questions.",
        inputSchema: {
            type: "object",
            properties: {
                resumeText: { type: "string", description: "Full text content of the candidate's resume" },
                jobDescription: { type: "string", description: "Full text content of the job description" },
                jobTitle: { type: "string", description: "Target job title" },
                companyName: { type: "string", description: "Hiring company name" },
                candidateName: { type: "string", description: "Candidate name for identification" },
                strictness: { type: "string", enum: ["lenient", "balanced", "strict"], description: "Matching strictness (default: balanced)" }
            },
            required: ["resumeText", "jobDescription"]
        }
    },
    {
        name: "screen_resume_batch",
        description: "Screen multiple candidates against their respective job descriptions. Returns summary statistics plus per-candidate results.",
        inputSchema: {
            type: "object",
            properties: {
                candidates: {
                    type: "array",
                    items: { type: "object" },
                    description: "Array of candidates (each with resumeText, jobDescription, optional candidateName/jobTitle/strictness)"
                },
                batchId: { type: "string", description: "Optional batch identifier" }
            },
            required: ["candidates"]
        }
    }
];

export function createServer() {
    return new Server(
        { name: SERVER_NAME, version: SERVER_VERSION },
        { capabilities: { tools: {} } }
    );
}

export async function handleToolCall(name, args) {
    if (name === "screen_resume") {
        const parsed = screenResumeSchema.parse(args);
        return await screenResume(parsed);
    }

    if (name === "screen_resume_batch") {
        const parsed = batchScreenResumeSchema.parse(args);
        return await batchScreenResume(parsed);
    }

    throw new Error(`Unknown tool: ${name}`);
}

export function setupServer() {
    const server = createServer();

    server.setRequestHandler(ListToolsRequestSchema, async () => ({
        tools: TOOL_DEFINITIONS
    }));

    server.setRequestHandler(CallToolRequestSchema, async (request) => {
        try {
            const { name, arguments: args } = request.params;
            const result = await handleToolCall(name, args);
            return { content: [{ type: "text", text: JSON.stringify(result, null, 2) }] };
        } catch (error) {
            if (error.name === "ZodError") {
                throw new Error(`Validation Error: ${error.message}`, { cause: error });
            }
            throw error;
        }
    });

    return server;
}

export async function testToolCall(name, args) {
    const result = await handleToolCall(name, args);
    return { content: [{ type: "text", text: JSON.stringify(result, null, 2) }] };
}
