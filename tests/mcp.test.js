import { jest } from "@jest/globals";

const mockCreate = jest.fn();

jest.unstable_mockModule("../src/llm.js", () => {
    const mockClient = {
        chat: { completions: { create: mockCreate } }
    };
    return {
        getLLMClient: jest.fn(() => mockClient),
        getModel: jest.fn(() => "gpt-4o-mini")
    };
});

const { testToolCall, TOOL_DEFINITIONS } = await import("../src/mcpServer.js");

const validResume = "Experienced engineer with 5 years in React, Node.js, TypeScript, AWS, Docker, PostgreSQL. BS Computer Science.";
const validJobDesc = "Senior Full-Stack Engineer. 3+ years React, Node.js, TypeScript, AWS, Docker required.";

describe("HR Resume Screener MCP Server", () => {
    afterEach(() => {
        jest.clearAllMocks();
    });

    it("lists available tools", () => {
        expect(TOOL_DEFINITIONS).toHaveLength(2);
        expect(TOOL_DEFINITIONS[0].name).toBe("screen_resume");
        expect(TOOL_DEFINITIONS[1].name).toBe("screen_resume_batch");
    });

    it("calls screen_resume with valid args", async () => {
        mockCreate.mockResolvedValue({
            choices: [{
                message: {
                    content: JSON.stringify({
                        overallScore: 88,
                        recommendation: "Strong Fit",
                        matchedSkills: ["React", "Node.js", "TypeScript", "AWS", "Docker"],
                        missingSkills: ["PostgreSQL"],
                        experienceScore: 80,
                        skillsScore: 90,
                        educationScore: 85,
                        strengths: ["Strong technical alignment"],
                        gaps: ["Database experience unclear"],
                        reasoning: "Excellent match for the role.",
                        interviewQuestions: ["Walk me through your full-stack experience"]
                    })
                }
            }]
        });

        const response = await testToolCall("screen_resume", {
            resumeText: validResume,
            jobDescription: validJobDesc,
            jobTitle: "Senior Full-Stack Engineer",
            candidateName: "Alice",
            strictness: "balanced"
        });

        expect(response.content[0].type).toBe("text");
        const data = JSON.parse(response.content[0].text);
        expect(data.overallScore).toBe(88);
        expect(data.recommendation).toBe("Strong Fit");
    });

    it("rejects screen_resume with short text", async () => {
        await expect(testToolCall("screen_resume", {
            resumeText: "Hi",
            jobDescription: "Senior role"
        })).rejects.toThrow(/at least 50/);
    });

    it("rejects unknown tool", async () => {
        await expect(testToolCall("unknown_tool", {})).rejects.toThrow("Unknown tool");
    });

    it("calls screen_resume_batch with valid args", async () => {
        mockCreate
            .mockResolvedValueOnce({
                choices: [{
                    message: {
                        content: JSON.stringify({
                            overallScore: 88, recommendation: "Strong Fit", matchedSkills: ["React"], missingSkills: [], experienceScore: 80, skillsScore: 85, educationScore: 90, strengths: ["Strong"], gaps: [], reasoning: "Great", interviewQuestions: ["Q1"]
                        })
                    }
                }]
            });

        const response = await testToolCall("screen_resume_batch", {
            candidates: [{
                resumeText: validResume,
                jobDescription: validJobDesc,
                candidateName: "Alice"
            }]
        });

        const data = JSON.parse(response.content[0].text);
        expect(data.totalCandidates).toBe(1);
        expect(data.strongFit).toBe(1);
    });
});
