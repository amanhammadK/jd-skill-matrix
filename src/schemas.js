import { z } from "zod";

export const screenResumeSchema = z.object({
    resumeText: z.string().min(50, "Resume text must be at least 50 characters").describe("Full text content of the candidate's resume"),
    jobDescription: z.string().min(50, "Job description must be at least 50 characters").describe("Full text content of the job description"),
    jobTitle: z.string().optional().describe("Target job title"),
    companyName: z.string().optional().describe("Hiring company name"),
    strictness: z.enum(["lenient", "balanced", "strict"]).optional().default("balanced").describe("How strict the matching criteria should be"),
    minScore: z.number().min(0).max(100).optional().default(0).describe("Minimum acceptable match score (0-100)")
});

export const batchScreenResumeSchema = z.object({
    candidates: z.array(z.object({
        resumeText: z.string().min(50),
        candidateName: z.string().optional().describe("Candidate name for identification"),
        jobDescription: z.string().min(50),
        jobTitle: z.string().optional(),
        strictness: z.enum(["lenient", "balanced", "strict"]).optional().default("balanced")
    })).min(1).max(50),
    batchId: z.string().optional()
});
