from datetime import datetime
from typing import Optional, List
from sqlmodel import SQLModel, Field
from pydantic import BaseModel, EmailStr

schema_name = 'mlops_serving'

# Database Model for API Users
class ApiUser(SQLModel, table=True):
    __tablename__ = "api_users"
    __table_args__ = {"schema": schema_name}
    
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(unique=True, index=True)
    email: str = Field(unique=True, index=True)
    hashed_password: str
    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=datetime.utcnow)

# Database Model for Churn Predictions
class ChurnPrediction(SQLModel, table=True):
    __tablename__ = "churn_predictions"
    __table_args__ = {"schema": schema_name}
    
    id: Optional[int] = Field(default=None, primary_key=True)
    customer_id: Optional[str] = Field(default=None)
    gender: str
    senior_citizen: int
    partner: str
    dependents: str
    tenure: int
    phone_service: str
    multiple_lines: str
    internet_service: str
    online_security: str
    online_backup: str
    device_protection: str
    tech_support: str
    streaming_tv: str
    streaming_movies: str
    contract: str
    paperless_billing: str
    payment_method: str
    monthly_charges: float
    total_charges: float
    prediction: int
    probability: float
    model_version: Optional[str] = Field(default=None)
    model_stage: Optional[str] = Field(default=None)
    prediction_time: datetime = Field(default_factory=datetime.utcnow, nullable=False)
    client_ip: str

# Request Model for Single Inference
class ChurnRequest(SQLModel):
    customerID: Optional[str] = Field(default=None)
    gender: str
    SeniorCitizen: int
    Partner: str
    Dependents: str
    tenure: int
    PhoneService: str
    MultipleLines: str
    InternetService: str
    OnlineSecurity: str
    OnlineBackup: str
    DeviceProtection: str
    TechSupport: str
    StreamingTV: str
    StreamingMovies: str
    Contract: str
    PaperlessBilling: str
    PaymentMethod: str
    MonthlyCharges: float
    TotalCharges: float

    class Config:
        json_schema_extra = {
            "example": {
                "customerID": "1234-ABCDE",
                "gender": "Female",
                "SeniorCitizen": 0,
                "Partner": "Yes",
                "Dependents": "No",
                "tenure": 12,
                "PhoneService": "Yes",
                "MultipleLines": "No",
                "InternetService": "Fiber optic",
                "OnlineSecurity": "No",
                "OnlineBackup": "Yes",
                "DeviceProtection": "No",
                "TechSupport": "No",
                "StreamingTV": "Yes",
                "StreamingMovies": "No",
                "Contract": "Month-to-month",
                "PaperlessBilling": "Yes",
                "PaymentMethod": "Electronic check",
                "MonthlyCharges": 70.35,
                "TotalCharges": 1397.475
            }
        }

# Response Model for Single Inference
class ChurnResponse(BaseModel):
    customer_id: Optional[str]
    prediction: int
    probability: float
    model_version: Optional[str]
    model_stage: Optional[str]
    prediction_time: datetime
    message: str

# Response Model for Batch Inference
class BatchChurnResponse(BaseModel):
    total_records: int
    scored_records: int
    saved_to_db: int
    model_version: Optional[str]
    model_stage: Optional[str]
    message: str

# LLM Humanized Explanation - Structured Output
class ChurnExplanation(BaseModel):
    """Structured explanation for churn prediction"""
    churn_statement: str = Field(
        description="A clear, human-readable sentence explaining if the customer will churn or not"
    )
    key_factors_summary: str = Field(
        description="Summary of the most important factors affecting this prediction based on SHAP values"
    )
    recommended_action: str = Field(
        description="Specific recommendation or offer to prevent churn or retain the customer"
    )

    class Config:
        json_schema_extra = {
            "example": {
                "churn_statement": "This customer has a high risk of churning (78% probability).",
                "key_factors_summary": "The main factors contributing to churn risk are: month-to-month contract, high monthly charges ($70.35), and lack of online security services.",
                "recommended_action": "Offer a discounted annual contract with free online security service to increase retention."
            }
        }

# Request Model for Humanized Explanation
class HumanizeRequest(ChurnRequest):
    """Request for humanized churn explanation (inherits all ChurnRequest fields)"""
    pass

# Response Model for Humanized Explanation
class HumanizeResponse(BaseModel):
    customer_id: Optional[str]
    prediction: int
    probability: float
    explanation: ChurnExplanation
    model_version: Optional[str]
    model_stage: Optional[str]
    prediction_time: datetime
