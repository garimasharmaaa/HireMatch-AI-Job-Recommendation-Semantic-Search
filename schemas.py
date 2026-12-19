from pydantic import BaseModel


class UserCreate(BaseModel):
    name: str = ""


class Preferences(BaseModel):
    locations: list[str] = []
    min_salary: int | None = None
    titles: list[str] = []
    remote: bool = False


class JobIn(BaseModel):
    title: str
    company: str
    location: str = ""
    salary_min: int | None = None
    salary_max: int | None = None
    description: str
    skills: list[str] = []


class JobUpdate(BaseModel):
    title: str | None = None
    company: str | None = None
    location: str | None = None
    salary_min: int | None = None
    salary_max: int | None = None
    description: str | None = None
    skills: list[str] | None = None


class FeedbackIn(BaseModel):
    job_id: int
    liked: bool


class ChatIn(BaseModel):
    message: str
