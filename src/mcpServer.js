import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { screenResumeSchema } from "./schemas.js";
import { screenResume } from "./screener.js";

/**
 * Sets up and returns the MCP Server instance
 * @returns {McpServer}
 */
export function setupServer() {
    const server = new McpServer({
        name: "hr-resume-screener",
        version: "1.0.0"
    });

    server.tool(
        "screen_resume",
        "Screen a resume against job requirements",
        screenResumeSchema.shape,
        async (args) => {
            try {
                const result = screenResume(args);
                return {
                    content: [
                        {
                            type: "text",
                            text: JSON.stringify(result, null, 2)
                        }
                    ]
                };
            } catch (err) {
                return {
                    content: [
                        {
                            type: "text",
                            text: `Screening failed: ${err.message}`
                        }
                    ],
                    isError: true
                };
            }
        }
    );

    return server;
}
