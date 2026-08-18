import re
import math
from collections import Counter


class ResumeScreener:

    SKILL_TAXONOMY = {
        "python": ["python", "py", "cpython"],
        "java": ["java", "jvm", "j2ee", "spring boot"],
        "javascript": ["javascript", "js", "ecmascript", "es6", "es2015"],
        "typescript": ["typescript", "ts"],
        "c++": ["c++", "cpp", "c plus plus"],
        "c#": ["c#", "csharp", "c sharp", ".net"],
        "ruby": ["ruby", "rails", "ruby on rails"],
        "go": ["go", "golang"],
        "rust": ["rust", "rustlang"],
        "php": ["php", "laravel", "symfony"],
        "swift": ["swift", "ios"],
        "kotlin": ["kotlin", "kt"],
        "sql": ["sql", "mysql", "mssql", "tsql"],
        "nosql": ["nosql", "dynamodb", "couchdb", "cassandra", "neo4j"],
        "mongodb": ["mongodb", "mongo"],
        "postgresql": ["postgresql", "postgres", "psql"],
        "redis": ["redis"],
        "elasticsearch": ["elasticsearch", "elastic", "kibana"],
        "react": ["react", "reactjs", "react.js"],
        "angular": ["angular", "angularjs"],
        "vue": ["vue", "vuejs", "vue.js"],
        "node": ["node", "nodejs", "node.js"],
        "django": ["django"],
        "flask": ["flask"],
        "fastapi": ["fastapi", "fast api"],
        "spring": ["spring", "springboot", "spring boot"],
        "aws": ["aws", "amazon web services"],
        "azure": ["azure", "microsoft azure"],
        "gcp": ["gcp", "google cloud", "google cloud platform"],
        "docker": ["docker", "containerization", "containers"],
        "kubernetes": ["kubernetes", "k8s"],
        "terraform": ["terraform", "infra as code"],
        "ci/cd": ["ci/cd", "ci cd", "continuous integration", "continuous deployment", "jenkins", "github actions", "gitlab ci"],
        "machine learning": ["machine learning", "ml", "supervised learning", "unsupervised learning"],
        "deep learning": ["deep learning", "neural network", "cnn", "rnn", "lstm", "transformer"],
        "nlp": ["nlp", "natural language processing", "text mining"],
        "computer vision": ["computer vision", "cv", "image processing", "opencv"],
        "ai": ["ai", "artificial intelligence", "intelligent systems"],
        "data science": ["data science", "data scientist", "statistical modeling"],
        "data analysis": ["data analysis", "analytics", "data analyst"],
        "data engineering": ["data engineering", "data pipeline", "etl", "data warehouse"],
        "pandas": ["pandas"],
        "numpy": ["numpy"],
        "scikit-learn": ["scikit-learn", "sklearn", "scikit learn"],
        "tensorflow": ["tensorflow", "tf"],
        "pytorch": ["pytorch", "torch"],
        "spacy": ["spacy", "spacy-nlp"],
        "hugging face": ["huggingface", "hugging face", "transformers library"],
        "git": ["git", "github", "gitlab", "bitbucket"],
        "html": ["html", "html5"],
        "css": ["css", "css3", "sass", "scss", "less"],
        "sass": ["sass", "scss"],
        "webpack": ["webpack"],
        "bash": ["bash", "shell", "shell scripting", "zsh"],
        "powershell": ["powershell", "pwsh"],
        "linux": ["linux", "ubuntu", "centos", "debian"],
        "agile": ["agile", "scrum", "kanban", "sprint"],
        "rest api": ["rest", "rest api", "restful", "restapis"],
        "graphql": ["graphql", "graph ql"],
        "grpc": ["grpc", "g rpc"],
        "kafka": ["kafka", "apache kafka"],
        "rabbitmq": ["rabbitmq", "amqp"],
        "microservices": ["microservices", "micro-service", "service oriented"],
        "oauth": ["oauth", "oauth2", "authentication"],
        "jwt": ["jwt", "json web token"],
        "security": ["security", "cybersecurity", "infosec", "encryption"],
        "penetration testing": ["penetration testing", "pentest", "ethical hacking"],
        "blockchain": ["blockchain", "web3", "solidity", "smart contract"],
        "figma": ["figma"],
        "photoshop": ["photoshop", "adobe photoshop"],
        "ux/ui": ["ux", "ui", "user experience", "user interface", "ux/ui"],
        "product management": ["product management", "product owner", "roadmap"],
        "project management": ["project management", "pmp", "prince2"],
        "communication": ["communication", "presenting", "public speaking"],
        "leadership": ["leadership", "team lead", "tech lead", "mentoring"],
        "problem solving": ["problem solving", "analytical", "critical thinking"],
        "r": [" r ", "r programming", "rstudio"],
        "matlab": ["matlab"],
        "sas": ["sas"],
        "tableau": ["tableau"],
        "power bi": ["power bi", "powerbi"],
        "looker": ["looker"],
        "spark": ["spark", "apache spark", "pyspark"],
        "hadoop": ["hadoop", "hdfs"],
        "airflow": ["airflow", "apache airflow"],
        "dbt": ["dbt", "data build tool"],
        "snowflake": ["snowflake"],
        "bigquery": ["bigquery", "big query"],
        "redshift": ["redshift", "amazon redshift"],
        "salesforce": ["salesforce", "sf", "crm"],
        "jira": ["jira", "atlassian"],
        "confluence": ["confluence"],
        "slack": ["slack"],
        "notion": ["notion"],
        "vercel": ["vercel"],
        "netlify": ["netlify"],
        "heroku": ["heroku"],
        "firebase": ["firebase"],
        "supabase": ["supabase"],
        "stripe": ["stripe"],
        "twilio": ["twilio"],
        "sendgrid": ["sendgrid"],
        "sentry": ["sentry"],
        "datadog": ["datadog"],
        "grafana": ["grafana"],
        "prometheus": ["prometheus"],
        "nginx": ["nginx"],
        "apache": ["apache", "apache httpd"],
        "iis": ["iis"],
        "load balancing": ["load balancing", "load balancer", "haproxy"],
        "cdn": ["cdn", "content delivery"],
        "dns": ["dns"],
        "networking": ["networking", "tcp/ip", "tcpip", "http", "https"],
        "virtualization": ["virtualization", "vmware", "hyper-v"],
        "serverless": ["serverless", "lambda", "aws lambda"],
        "edge computing": ["edge computing", "edge"],
        "iot": ["iot", "internet of things", "embedded"],
        "ar/vr": ["ar", "vr", "augmented reality", "virtual reality", "mixed reality"],
        "quantum computing": ["quantum computing", "qubits", "quantum"],
        "bioinformatics": ["bioinformatics", "genomics", "proteomics"],
        "robotics": ["robotics", "ros", "autonomous"],
        "devops": ["devops", "dev ops", "infrastructure"],
        "sre": ["sre", "site reliability", "reliability engineering"],
        "observability": ["observability", "tracing", "monitoring", "logging"],
        "testing": ["testing", "unit testing", "integration testing", "e2e", "end to end"],
        "qa": ["qa", "quality assurance", "test automation"],
        "performance": ["performance", "optimization", "profiling", "benchmarking"],
        "scalability": ["scalability", "scaling", "horizontal scaling", "vertical scaling"],
        "regex": ["regex", "regular expressions"],
        "api design": ["api design", "api architecture"],
        "system design": ["system design", "architecture", "distributed systems"],
        "algorithms": ["algorithms", "data structures", "leetcode"],
        "design patterns": ["design patterns", "gang of four", "gof"],
        "solid principles": ["solid", "single responsibility", "open closed"],
        "clean code": ["clean code", "refactoring", "code review"],
        "technical writing": ["technical writing", "documentation", "docs"],
        "mentoring": ["mentoring", "coaching", "teaching"],
        "cross-functional": ["cross-functional", "cross functional", "stakeholder"],
        "remote work": ["remote", "distributed team", "work from home"],
    }

    EDUCATION_LEVELS = {
        "phd": 5, "doctorate": 5, "doctoral": 5, "ph.d": 5, "phd candidate": 5,
        "master": 4, "m.s": 4, "m.a": 4, "mba": 4, "msc": 4, "ma": 4,
        "m.s.": 4, "m.a.": 4, "master's": 4, "postgraduate": 4, "graduate": 4,
        "bachelor": 3, "b.s": 3, "b.a": 3, "bsc": 3, "ba": 3,
        "b.s.": 3, "b.a.": 3, "bachelors": 3, "undergraduate": 3,
        "associate": 2, "a.s": 2, "a.a": 2, "diploma": 2,
        "high school": 1, "secondary": 1, "ged": 1,
    }

    STOP_WORDS = {
        "the", "a", "an", "and", "or", "for", "with", "that", "this", "are",
        "was", "were", "have", "has", "had", "been", "being", "will", "would",
        "can", "could", "should", "must", "shall", "may", "might", "do", "does",
        "did", "doing", "to", "of", "in", "on", "at", "by", "from", "as",
        "into", "through", "during", "before", "after", "above", "below",
        "between", "under", "over", "about", "up", "down", "out", "off",
        "than", "then", "so", "no", "not", "only", "own", "same", "other",
        "such", "each", "every", "both", "few", "more", "most", "some", "any",
        "all", "also", "just", "too", "very", "here", "there", "where",
        "when", "how", "what", "which", "who", "whom", "whose", "why",
        "i", "me", "my", "we", "our", "you", "your", "he", "him", "his",
        "she", "her", "it", "its", "they", "them", "their",
    }

    def screen(self, resume_text: str, job_requirements: str) -> dict:
        resume_lower = resume_text.lower()
        req_lower = job_requirements.lower()

        resume_skills = self._extract_skills(resume_lower)
        required_skills = self._extract_skills(req_lower)
        preferred_skills = self._extract_preferred_skills(req_lower)

        skill_match = self._compute_skill_match(resume_skills, required_skills)
        education_score = self._compute_education_score(resume_lower, req_lower)
        experience_years = self._extract_experience_years(resume_lower)
        experience_score = self._compute_experience_score(experience_years, req_lower)
        keyword_density = self._compute_keyword_density(resume_lower, req_lower)
        resume_level = self._detect_education_level(resume_lower)

        match_score = self._weighted_score(skill_match, education_score, experience_score, keyword_density)

        found = sorted(required_skills & resume_skills)
        missing = sorted(required_skills - resume_skills)

        recommendation = self._get_recommendation(match_score, len(missing), len(required_skills))

        return {
            "match_score": round(match_score, 1),
            "skills_found": found,
            "skills_missing": missing,
            "education_level": resume_level,
            "experience_years": experience_years,
            "recommendation": recommendation,
        }

    def _fuzzy_match(self, word: str, candidates: list[str], threshold: float = 0.7) -> str | None:
        if word in candidates:
            return word
        for c in candidates:
            if word in c or c in word:
                return c
        for c in candidates:
            max_len = max(len(word), len(c))
            if max_len == 0:
                continue
            common = sum(1 for a, b in zip(word, c) if a == b)
            similarity = common / max_len
            if similarity >= threshold:
                return c
        return None

    def _extract_skills(self, text: str) -> set:
        found = set()
        for canonical, variants in self.SKILL_TAXONOMY.items():
            for variant in variants:
                pattern = r'\b' + re.escape(variant) + r'\b'
                if re.search(pattern, text):
                    found.add(canonical)
                    break
        words = re.findall(r'\b[a-z][a-z0-9+#./-]{1,30}\b', text)
        unique_words = list(set(w for w in words if w not in self.STOP_WORDS and len(w) >= 2))
        for word in unique_words:
            match = self._fuzzy_match(word, list(self.SKILL_TAXONOMY.keys()), threshold=0.8)
            if match:
                found.add(match)
        return found

    def _extract_preferred_skills(self, text: str) -> set:
        preferred_section = ""
        lines = text.split('\n')
        capture = False
        for line in lines:
            if any(kw in line for kw in ["preferred", "nice to have", "bonus", "plus", "desired"]):
                capture = True
            elif capture and line.strip() and any(kw in line for kw in ["required", "must have", "qualifications", "requirements", "responsibilities"]):
                capture = False
            if capture:
                preferred_section += line + " "
        return self._extract_skills(preferred_section) if preferred_section.strip() else set()

    def _compute_skill_match(self, resume_skills: set, required_skills: set) -> float:
        if not required_skills:
            return 100.0
        matched = len(resume_skills & required_skills)
        partial = sum(1 for r in required_skills - resume_skills if self._fuzzy_match(r, list(resume_skills), threshold=0.6) is not None)
        return ((matched + partial * 0.5) / len(required_skills)) * 100

    def _detect_education_level(self, text: str) -> str:
        best_level = 0
        best_name = "Not specified"
        for term, level in self.EDUCATION_LEVELS.items():
            pattern = r'\b' + re.escape(term) + r'\b'
            if re.search(pattern, text) and level > best_level:
                best_level = level
                if level == 5:
                    best_name = "PhD/Doctorate"
                elif level == 4:
                    best_name = "Master's"
                elif level == 3:
                    best_name = "Bachelor's"
                elif level == 2:
                    best_name = "Associate's"
                elif level == 1:
                    best_name = "High School"
        return best_name

    def _compute_education_score(self, resume_text: str, req_text: str) -> float:
        resume_level = 0
        for term, level in self.EDUCATION_LEVELS.items():
            if re.search(r'\b' + re.escape(term) + r'\b', resume_text):
                resume_level = max(resume_level, level)
        req_level = 0
        for term, level in self.EDUCATION_LEVELS.items():
            if re.search(r'\b' + re.escape(term) + r'\b', req_text):
                req_level = max(req_level, level)
        if req_level == 0:
            return 80.0
        if resume_level >= req_level:
            return 100.0
        if resume_level == 0:
            return 50.0
        ratio = resume_level / req_level
        return max(0, ratio * 100)

    def _extract_experience_years(self, text: str) -> int:
        patterns = [
            r'(\d+)\+?\s*years?(?:\s*(?:of)?\s*(?:experience|exp))?',
            r'experience\s*:\s*(\d+)\+?\s*years?',
            r'(\d+)\+?\s*years?\s*(?:in|with|of)',
            r'over\s+(\d+)\s*years?',
            r'(\d+)\s*-\s*\d+\s*years?\s*(?:experience|exp)',
        ]
        years = []
        for pattern in patterns:
            matches = re.findall(pattern, text, re.IGNORECASE)
            for m in matches:
                try:
                    years.append(int(m))
                except ValueError:
                    pass
        return max(years) if years else 0

    def _compute_experience_score(self, years: int, req_text: str) -> float:
        req_match = re.search(r'(\d+)\+?\s*years?', req_text)
        if not req_match:
            return 80.0 if years > 0 else 50.0
        required = int(req_match.group(1))
        if required == 0:
            return 100.0
        if years >= required:
            return 100.0
        ratio = years / required
        return max(0, ratio * 100)

    def _compute_keyword_density(self, resume_text: str, req_text: str) -> float:
        req_words = [w for w in re.findall(r'\b[a-z]{3,}\b', req_text) if w not in self.STOP_WORDS]
        if not req_words:
            return 50.0
        freq = Counter(req_words)
        total_req = len(req_words)
        hits = 0
        for word, count in freq.items():
            if word in resume_text:
                hits += count
        return min(100.0, (hits / total_req) * 100) if total_req > 0 else 50.0

    def _weighted_score(self, skill: float, edu: float, exp: float, kw: float) -> float:
        return skill * 0.40 + edu * 0.20 + exp * 0.20 + kw * 0.20

    def _get_recommendation(self, score: float, missing_count: int, total_required: int) -> str:
        miss_ratio = missing_count / total_required if total_required > 0 else 0
        if score >= 80 and miss_ratio <= 0.1:
            return "Strong match - schedule interview"
        if score >= 65 and miss_ratio <= 0.25:
            return "Good match - consider for interview"
        if score >= 50:
            return "Partial match - review manually"
        return "Weak match - likely not a fit"


if __name__ == "__main__":
    screener = ResumeScreener()
    print(screener.screen(
        "5 years Python and machine learning experience. BS in Computer Science. Proficient in AWS, Docker, SQL. Built REST APIs with FastAPI and Django.",
        "Looking for Python developer with AI/ML experience, AWS, 3+ years. Bachelor's degree required."
    ))
