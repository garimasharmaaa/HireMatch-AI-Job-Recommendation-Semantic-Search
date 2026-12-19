"""Taxonomy-based skill extraction (fast, deterministic, no API needed)."""
import re

TAXONOMY: dict[str, list[str]] = {
    "python": ["python"], "java": ["java"], "javascript": ["javascript", "js", "es6"],
    "typescript": ["typescript"], "c++": ["c++"], "c#": ["c#"], "go": ["golang", "go lang"],
    "rust": ["rust"], "sql": ["sql", "t-sql"], "postgresql": ["postgresql", "postgres", "pgvector"],
    "mysql": ["mysql"], "mongodb": ["mongodb", "mongo"], "redis": ["redis"],
    "fastapi": ["fastapi"], "flask": ["flask"], "django": ["django"], "spring boot": ["spring boot", "spring"],
    "node.js": ["node.js", "nodejs", "node"], "react": ["react", "react.js", "reactjs"],
    "next.js": ["next.js", "nextjs"], "vue": ["vue", "vue.js"], "angular": ["angular"],
    "html": ["html", "html5"], "css": ["css", "css3", "sass"], "tailwind": ["tailwind"],
    "rest apis": ["rest", "rest api", "restful", "rest apis"], "graphql": ["graphql"],
    "microservices": ["microservices"], "docker": ["docker", "containerization"],
    "kubernetes": ["kubernetes", "k8s"], "terraform": ["terraform"], "ansible": ["ansible"],
    "aws": ["aws", "amazon web services"], "gcp": ["gcp", "google cloud"], "azure": ["azure"],
    "linux": ["linux", "bash", "shell scripting"], "git": ["git", "github", "gitlab"],
    "ci/cd": ["ci/cd", "cicd", "jenkins", "github actions", "gitlab ci"],
    "prometheus": ["prometheus"], "grafana": ["grafana"], "kafka": ["kafka"], "airflow": ["airflow"],
    "spark": ["spark", "pyspark"], "hadoop": ["hadoop"], "dbt": ["dbt"], "snowflake": ["snowflake"],
    "pandas": ["pandas"], "numpy": ["numpy"], "scikit-learn": ["scikit-learn", "sklearn"],
    "pytorch": ["pytorch"], "tensorflow": ["tensorflow", "keras"],
    "machine learning": ["machine learning", "ml"], "deep learning": ["deep learning", "neural networks"],
    "nlp": ["nlp", "natural language processing"], "computer vision": ["computer vision", "opencv"],
    "llm": ["llm", "llms", "large language models", "gpt"], "rag": ["rag", "retrieval augmented generation", "retrieval-augmented generation"],
    "langchain": ["langchain"], "langgraph": ["langgraph"], "hugging face": ["hugging face", "huggingface", "transformers"],
    "faiss": ["faiss"], "vector databases": ["vector database", "vector databases", "pinecone", "weaviate", "chroma"],
    "mlops": ["mlops", "mlflow", "kubeflow"], "statistics": ["statistics", "statistical analysis", "hypothesis testing"],
    "a/b testing": ["a/b testing", "ab testing", "experimentation"], "tableau": ["tableau"],
    "power bi": ["power bi", "powerbi"], "excel": ["excel"], "data visualization": ["data visualization", "dashboards", "matplotlib", "seaborn", "plotly"],
    "etl": ["etl", "data pipelines", "data pipeline"], "data modeling": ["data modeling", "data warehousing"],
    "streamlit": ["streamlit"], "agile": ["agile", "scrum"], "testing": ["pytest", "unit testing", "jest", "test automation"],
    "system design": ["system design"], "figma": ["figma"], "accessibility": ["accessibility", "wcag"],
}

_PATTERNS = {
    canon: re.compile(r"(?<![\w+#.])(" + "|".join(re.escape(a) for a in aliases) + r")(?![\w+#])", re.I)
    for canon, aliases in TAXONOMY.items()
}


def extract_skills(text: str) -> list[str]:
    return sorted(c for c, p in _PATTERNS.items() if p.search(text or ""))
