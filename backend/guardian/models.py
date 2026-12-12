from pydantic import BaseModel, ConfigDict, Field, field_validator
from typing import Literal

Category = Literal['concurrency', 'dependency', 'migration', 'permissions', 'secret_drift', 'timeout', 'other']

class StrictModel(BaseModel):
    model_config = ConfigDict(extra='forbid', str_strip_whitespace=True)

class Login(StrictModel):
    password: str = Field('', max_length=300)

class Connections(StrictModel):
    hindsight_key: str = Field('', max_length=500)
    groq_key: str = Field('', max_length=500)
    groq_model: str = Field('openai/gpt-oss-120b', pattern=r'^[a-zA-Z0-9/_.-]{1,100}$')

class ReviewInput(StrictModel):
    title: str = Field('Deployment configuration review', min_length=1, max_length=200)
    diff: str = Field(..., min_length=1, max_length=45000)
    service: str = Field('atlas-inference', pattern=r'^[a-zA-Z0-9_.-]{1,70}$')
    environment: Literal['production', 'staging', 'development'] = 'production'
    memory_enabled: bool = True
    use_ai: bool = True
    head_sha: str | None = Field(None, pattern=r'^[a-fA-F0-9]{7,64}$')
    source_url: str | None = Field(None, max_length=250)
    context_incomplete: bool = False

class IncidentInput(StrictModel):
    title: str = Field(..., min_length=5, max_length=200)
    service: str = Field('atlas-inference', pattern=r'^[a-zA-Z0-9_.-]{1,70}$')
    environment: Literal['production', 'staging', 'development'] = 'production'
    category: Category = 'concurrency'
    description: str = Field(..., min_length=10, max_length=6000)
    root_cause: str = Field(..., min_length=5, max_length=2500)
    prevention: str = Field(..., min_length=5, max_length=2500)
    failed_fixes: list[str] = Field(default_factory=list, max_length=8)
    verification: Literal['human_confirmed', 'unverified'] = 'human_confirmed'
    max_workers: int | None = Field(None, ge=1, le=1000)
    synthetic: bool = False
    supersedes: str | None = Field(None, max_length=70)

    @field_validator('failed_fixes')
    @classmethod
    def bound_fixes(cls, value):
        if any(len(x) > 500 for x in value):
            raise ValueError('Each attempted fix must be under 500 characters')
        return value

class FeedbackInput(StrictModel):
    decision: Literal['accepted', 'modified', 'rejected']
    outcome: Literal['passed', 'failed', 'unknown']
    remedy: str = Field(..., min_length=3, max_length=1500)
    notes: str = Field('', max_length=2000)

class RetireInput(StrictModel):
    reason: str = Field(..., min_length=5, max_length=1000)

class PRInput(StrictModel):
    url: str = Field(..., min_length=10, max_length=250)

class DraftInput(StrictModel):
    logs: str = Field(..., min_length=30, max_length=12000)
    service: str = Field('atlas-inference', pattern=r'^[a-zA-Z0-9_.-]{1,70}$')
    environment: Literal['production', 'staging', 'development'] = 'production'
