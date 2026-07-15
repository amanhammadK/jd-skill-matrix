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

const { screenResume, batchScreenResume } = await import("../src/screener.js");

const validResume = `Experienced software engineer with 5 years building full-stack applications.
Skills: JavaScript, TypeScript, React, Node.js, Python, AWS, Docker, PostgreSQL.
Led teams of 3-5 engineers, designed microservices architecture, implemented CI/CD pipelines.
Bachelor's in Computer Science from MIT.`;
const validJobDesc = `Senior Full-Stack Engineer required. 3+ years experience with React, Node.js, TypeScript.
Experience with cloud services (AWS/GCP), containerization (Docker), and relational databases.
Strong communication and team leadership skills required.`;

describe("Resume Screener", () => {
    afterEach(() => {
        jest.clearAllMocks();
    });

    it("analyzes resume and returns structured assessment", async () => {
        mockCreate.mockResolvedValue({
            choices: [{
                message: {
                    content: JSON.stringify({
                        overallScore: 82,
                        recommendation: "Strong Fit",
                        matchedSkills: ["React", "Node.js", "TypeScript", "AWS", "Docker", "PostgreSQL"],
                        missingSkills: ["GCP"],
                        experienceScore: 75,
                        skillsScore: 85,
                        educationScore: 90,
                        strengths: ["Strong full-stack experience", "Team leadership", "Cloud infrastructure"],
                        gaps: ["No GCP experience mentioned"],
                        reasoning: "Candidate has strong alignment with all key requirements.",
                        interviewQuestions: ["Describe a challenging microservice you designed"]
                    })
                }
            }]
        });

        const result = await screenResume({
            resumeText: validResume,
            jobDescription: validJobDesc,
            jobTitle: "Senior Full-Stack Engineer",
            candidateName: "John Doe",
            strictness: "balanced"
        });

        expect(result.overallScore).toBe(82);
        expect(result.recommendation).toBe("Strong Fit");
        expect(result.matchedSkills).toContain("React");
        expect(result.strengths.length).toBeGreaterThan(0);
        expect(result.candidateName).toBe("John Doe");
    });

    it("handles LLM returning empty content", async () => {
        mockCreate.mockResolvedValue({
            choices: [{ message: { content: null } }]
        });

        await expect(screenResume({
            resumeText: validResume,
            jobDescription: validJobDesc
        })).rejects.toThrow("LLM returned empty response");
    });

    it("handles malformed JSON from LLM", async () => {
        mockCreate.mockResolvedValue({
            choices: [{ message: { content: "not json" } }]
        });

        await expect(screenResume({
            resumeText: validResume,
            jobDescription: validJobDesc
        })).rejects.toThrow(SyntaxError);
    });

    it("handles API errors", async () => {
        mockCreate.mockRejectedValue(new Error("Rate limit exceeded"));

        await expect(screenResume({
            resumeText: validResume,
            jobDescription: validJobDesc
        })).rejects.toThrow("Rate limit exceeded");
    });

    it("handles strict mode with lower scores", async () => {
        mockCreate.mockResolvedValue({
            choices: [{
                message: {
                    content: JSON.stringify({
                        overallScore: 45,
                        recommendation: "Poor Fit",
                        matchedSkills: ["React"],
                        missingSkills: ["Node.js", "TypeScript", "AWS", "Docker", "PostgreSQL", "GCP", "Leadership"],
                        experienceScore: 30,
                        skillsScore: 40,
                        educationScore: 80,
                        strengths: ["Frontend experience with React"],
                        gaps: ["Missing backend and cloud skills required"],
                        reasoning: "Significant skill gaps for the senior role.",
                        interviewQuestions: []
                    })
                }
            }]
        });

        const result = await screenResume({
            resumeText: validResume,
            jobDescription: validJobDesc,
            strictness: "strict"
        });

        expect(result.overallScore).toBeLessThan(50);
        expect(result.recommendation).toBe("Poor Fit");
    });

    it("processes batch of candidates", async () => {
        mockCreate
            .mockResolvedValueOnce({
                choices: [{
                    message: {
                        content: JSON.stringify({
                            overallScore: 82, recommendation: "Strong Fit", matchedSkills: ["React"], missingSkills: [], experienceScore: 70, skillsScore: 85, educationScore: 90, strengths: ["Good match"], gaps: [], reasoning: "Strong candidate", interviewQuestions: ["Q1"]
                        })
                    }
                }]
            })
            .mockResolvedValueOnce({
                choices: [{
                    message: {
                        content: JSON.stringify({
                            overallScore: 35, recommendation: "Poor Fit", matchedSkills: [], missingSkills: ["React", "Node.js"], experienceScore: 20, skillsScore: 25, educationScore: 50, strengths: [], gaps: ["No relevant experience"], reasoning: "Not a match", interviewQuestions: []
                        })
                    }
                }]
            });

        const result = await batchScreenResume({
            candidates: [
                { resumeText: validResume, jobDescription: validJobDesc, candidateName: "Alice" },
                { resumeText: "Junior designer with 1 year experience.", jobDescription: validJobDesc, candidateName: "Bob" }
            ]
        });

        expect(result.totalCandidates).toBe(2);
        expect(result.strongFit).toBe(1);
        expect(result.poorFit).toBe(1);
        expect(result.results).toHaveLength(2);
    });
});
