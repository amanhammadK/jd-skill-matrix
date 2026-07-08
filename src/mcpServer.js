import { Server } from "@modelcontextprotocol/sdk/server/index.js";
import { CallToolRequestSchema, ListToolsRequestSchema } from "@modelcontextprotocol/sdk/types.js";
import { screenResumeSchema } from "./schemas.js";

export class HRResumeScreenerServer {
    constructor() {
        this.server = new Server(
            {
                name: "hr-resume-screener",
                version: "1.0.0"
            },
            {
                capabilities: {
                    tools: {}
                }
            }
        );

        this.setupHandlers();
    }

    setupHandlers() {
        this.server.setRequestHandler(ListToolsRequestSchema, async () => {
            return {
                tools: [
                    {
                        name: "screen_resume",
                        description: "Simulate screening a resume against a job description.",
                        inputSchema: {
                            type: "object",
                            properties: {
                                resumeText: { type: "string" },
                                jobDescription: { type: "string" }
                            },
                            required: ["resumeText", "jobDescription"]
                        }
                    }
                ]
            };
        });

        this.server.setRequestHandler(CallToolRequestSchema, async (request) => {
            try {
                if (request.params.name === "screen_resume") {
                    const args = screenResumeSchema.parse(request.params.arguments);

                    // Basic mock scoring logic: count common words > 4 chars
                    const getWords = (text) => text.toLowerCase().match(/\b[a-z]{5,}\b/g) || [];
                    const resumeWords = new Set(getWords(args.resumeText));
                    const jdWords = new Set(getWords(args.jobDescription));

                    let matchCount = 0;
                    const matchedKeywords = [];
                    for (const word of resumeWords) {
                        if (jdWords.has(word)) {
                            matchCount++;
                            matchedKeywords.push(word);
                        }
                    }

                    const maxPossible = jdWords.size || 1;
                    const score = Math.min(100, Math.round((matchCount / maxPossible) * 100 * 2)); // Artificial inflation for mock

                    const recommendation =
                        score >= 70 ? "Strong Fit" : score >= 40 ? "Potential Fit" : "Poor Fit";

                    const result = {
                        matchScore: score,
                        recommendation,
                        matchedKeywords: matchedKeywords.slice(0, 10), // Top 10
                        missingKeywordsCount: Math.max(0, jdWords.size - matchCount)
                    };

                    return {
                        content: [{ type: "text", text: JSON.stringify(result, null, 2) }]
                    };
                }

                throw new Error(`Unknown tool: ${request.params.name}`);
            } catch (error) {
                if (error.name === "ZodError") {
                    throw new Error(`Validation Error: ${error.message}`, { cause: error });
                }
                throw error;
            }
        });
    }

    getServer() {
        return this.server;
    }
}
