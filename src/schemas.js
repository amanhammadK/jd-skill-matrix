import { z } from "zod";

export const screenResumeSchema = z.object({
    resumeText: z.string().min(1).describe("The text content of the candidate's resume"),
    jobRequirements: z.array(z.string()).describe("A list of required skills or qualifications")
});
