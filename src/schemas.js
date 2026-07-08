import { z } from "zod";

export const screenResumeSchema = z.object({
    resumeText: z.string().describe("The text content of the candidate's resume"),
    jobDescription: z.string().describe("The text content of the job description")
});
