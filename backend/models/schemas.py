from typing import List, Optional, Dict, Any, Union
from pydantic import BaseModel, Field


class StudentProfile(BaseModel):
    full_name: Optional[str] = Field(default=None, description="Student's full name")
    nationality: Optional[str] = Field(default="Egyptian", description="Student's country of citizenship")
    age: Optional[int] = Field(default=None, description="Student's age in years")
    
    # Academic background
    academic_status: Optional[str] = Field(
        default=None, 
        description="Current Student, Final Year Student, or Graduated"
    )
    current_education_level: Optional[str] = Field(
        default=None, 
        description="e.g. Bachelor's, Master's, High School"
    )
    target_degree: Optional[str] = Field(
        default="Master's", 
        description="Bachelor's, Master's, PhD, Summer Exchange, or Other"
    )
    field_of_study: Optional[str] = Field(
        default=None, 
        description="e.g. Computer Science, Mechanical Engineering, Public Policy"
    )
    graduation_year: Optional[int] = Field(default=None, description="Expected or past graduation year")
    gpa: Optional[float] = Field(default=None, description="Grade point average")
    gpa_scale: Optional[float] = Field(default=4.0, description="GPA scale maximum: 4.0, 5.0, 10.0, or 100.0")
    
    # Language proficiency
    has_english_test: Optional[bool] = Field(default=None, description="Whether student has taken an English proficiency test")
    english_test_type: Optional[str] = Field(default=None, description="IELTS, TOEFL, Duolingo, Other")
    english_test_score: Optional[float] = Field(default=None, description="Numerical test score")
    english_test_date: Optional[str] = Field(default=None, description="Date test was taken")
    
    # Preferences
    preferred_countries: List[str] = Field(default_factory=list, description="Target study destinations")
    preferred_fields: List[str] = Field(default_factory=list, description="Preferred fields of study")
    funding_preference: Optional[str] = Field(
        default="Any", 
        description="Fully Funded, Partially Funded, or Any"
    )
    preferred_degree_level: Optional[str] = Field(default=None, description="Preferred degree or program type")


class CriterionDetail(BaseModel):
    status: str = Field(description="'Match', 'No Match', or 'Unknown'")
    details: str = Field(description="Clear explanation of the evaluation")
    user_value: Optional[Any] = Field(default=None, description="Value from student profile")
    required_value: Optional[Any] = Field(default=None, description="Requirement from scholarship record")


class MatchingResult(BaseModel):
    scholarship_id: str
    scholarship_name: str
    university: str
    country: str
    degree_levels: List[str]
    fields: List[str]
    eligibility_status: str = Field(description="'Eligible', 'Potentially Eligible', or 'Not Eligible'")
    matching_criteria: List[str] = Field(default_factory=list)
    unmet_criteria: List[str] = Field(default_factory=list)
    missing_information: List[str] = Field(default_factory=list)
    matching_explanation: str
    criteria_breakdown: Dict[str, CriterionDetail]
    scholarship_data_status: str = Field(description="'official' or 'illustrative'")
    official_source: Optional[str] = None
    last_verified: Optional[str] = None
    preference_score: float = Field(default=0.0, description="Deterministic ranking score (not admission probability)")
    funding_type: str
    stipend_amount: Optional[str] = None
    description: str
    application_deadline: Optional[str] = None
    application_url: Optional[str] = None


class MatchRequest(BaseModel):
    profile: StudentProfile
    query: Optional[str] = None
    country_filter: Optional[str] = None
    funding_filter: Optional[str] = None
    degree_filter: Optional[str] = None


class MatchResponse(BaseModel):
    total_evaluated: int
    eligible_count: int
    potentially_eligible_count: int
    not_eligible_count: int
    results: List[MatchingResult]


class ChatMessage(BaseModel):
    role: str = Field(description="'user', 'assistant', or 'system'")
    content: str


class ChatRequest(BaseModel):
    message: str
    profile: Optional[StudentProfile] = None
    history: List[ChatMessage] = Field(default_factory=list)


class SourceItem(BaseModel):
    scholarship_id: str
    scholarship_name: str
    official_url: Optional[str] = None
    source_url: Optional[str] = None
    last_verified: Optional[str] = None
    data_status: str


class ChatResponse(BaseModel):
    assistant_message: str
    relevant_scholarships: List[MatchingResult] = Field(default_factory=list)
    sources: List[SourceItem] = Field(default_factory=list)
    missing_profile_fields: List[str] = Field(default_factory=list)
