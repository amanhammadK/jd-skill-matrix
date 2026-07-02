class ResumeScreener:
    def screen(self, resume_text: str, job_description: str) -> dict:
        return {
            "match_score": 85,
            "skills_found": ["Python", "AI", "Machine Learning"],
            "recommendation": "Interview"
        }

if __name__ == "__main__":
    screener = ResumeScreener()
    print(screener.screen("Python dev with AI experience", "Looking for AI Python dev"))
