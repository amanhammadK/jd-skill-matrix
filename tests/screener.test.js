import { screenResume } from "../src/screener.js";

describe("Screener Logic", () => {
    it("should screen a resume", () => {
        const result = screenResume({
            resumeText: "Experienced in JavaScript, React, and Node.js",
            jobRequirements: ["JavaScript", "Python"]
        });
        expect(result.matchedSkills.length).toBe(1);
        expect(result.missingSkills[0]).toBe("Python");
        expect(result.matchPercentage).toBe(50);
        expect(result.isRecommended).toBe(false);
    });
});
