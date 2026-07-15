import { getLLMClient, getModel } from "./llm.js";

const SYSTEM_PROMPT = `You are an expert HR screener and technical recruiter. Analyze the resume against the job description and determine candidate fit.

Evaluate these dimensions:
1. Skills Match — direct overlap of required skills vs candidate skills
2. Experience Level — years of experience, seniority, relevance
3. Education & Certifications — required degrees, certifications
4. Domain Knowledge — industry-specific expertise
5. Soft Skills & Culture Fit — inferred from resume language

Return a JSON object with EXACTLY these fields:
{
  "overallScore": <integer 0-100>,
  "recommendation": "Strong Fit" | "Potential Fit" | "Poor Fit",
  "matchedSkills": ["<skill1>", "<skill2>", ...],
  "missingSkills": ["<skill1>", ...],
  "experienceScore": <integer 0-100>,
  "skillsScore": <integer 0-100>,
  "educationScore": <integer 0-100>,
  "strengths": ["<strength1>", ...],
  "gaps": ["<gap1>", ...],
  "reasoning": "<detailed explanation of the assessment>",
  "interviewQuestions": ["<question1>", ...]
}

Strictness levels:
- lenient: consider transferable skills, adjacent experience
- balanced: standard matching
- strict: require explicit keyword and experience matches`;

function buildContext(args) {
    return [
        `Job Title: ${args.jobTitle || "Not specified"}`,
        `Company: ${args.companyName || "Not specified"}`,
        `Strictness: ${args.strictness || "balanced"}`,
        `---`,
        `JOB DESCRIPTION:`,
        args.jobDescription,
        `---`,
        `RESUME:`,
        args.resumeText
    ].join("\n");
}

export async function screenResume(args) {
    const client = getLLMClient();
    const modelName = getModel();

    const context = buildContext(args);

    const response = await client.chat.completions.create({
        model: modelName,
        messages: [
            { role: "system", content: SYSTEM_PROMPT },
            { role: "user", content: `Screen this candidate against the job:\n\n${context}` }
        ],
        response_format: { type: "json_object" },
        temperature: 0.1,
        max_tokens: 2000
    });

    const content = response.choices[0]?.message?.content;
    if (!content) throw new Error("LLM returned empty response");

    const result = JSON.parse(content);

    return {
        overallScore: result.overallScore,
        recommendation: result.recommendation,
        matchedSkills: result.matchedSkills || [],
        missingSkills: result.missingSkills || [],
        experienceScore: result.experienceScore || 0,
        skillsScore: result.skillsScore || 0,
        educationScore: result.educationScore || 0,
        strengths: result.strengths || [],
        gaps: result.gaps || [],
        reasoning: result.reasoning || "",
        interviewQuestions: result.interviewQuestions || [],
        candidateName: args.candidateName || "",
        jobTitle: args.jobTitle || "",
        companyName: args.companyName || "",
        screenedAt: new Date().toISOString()
    };
}

export async function batchScreenResume(args) {
    const results = [];
    for (const candidate of args.candidates) {
        const result = await screenResume(candidate);
        results.push(result);
    }
    return {
        batchId: args.batchId || `batch_${Date.now()}`,
        totalCandidates: results.length,
        strongFit: results.filter(r => r.recommendation === "Strong Fit").length,
        potentialFit: results.filter(r => r.recommendation === "Potential Fit").length,
        poorFit: results.filter(r => r.recommendation === "Poor Fit").length,
        results
    };
}
