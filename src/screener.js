/**
 * Screens a resume against job requirements
 * @param {Object} args Arguments
 * @returns {Object} Result of screening
 */
export function screenResume({ resumeText, jobRequirements }) {
    const textLower = resumeText.toLowerCase();

    const matchedSkills = jobRequirements.filter((req) => textLower.includes(req.toLowerCase()));

    const matchPercentage = (matchedSkills.length / jobRequirements.length) * 100;
    const isRecommended = matchPercentage >= 70;

    return {
        matchedSkills,
        missingSkills: jobRequirements.filter((req) => !matchedSkills.includes(req)),
        matchPercentage,
        isRecommended
    };
}
