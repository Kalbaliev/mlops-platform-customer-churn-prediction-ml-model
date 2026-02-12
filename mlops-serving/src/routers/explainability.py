"""
Explainability router for LLM-powered churn explanations
"""
from fastapi import APIRouter, HTTPException, Depends
from auth import AuthHandler
from models import HumanizeRequest, HumanizeResponse
import pandas as pd

router = APIRouter(prefix="/api/v1/explainability", tags=["Explainability"])
auth_handler = AuthHandler()

# Global references (set by main.py)
inference_model = None
churn_explainer = None


def get_services():
    """Dependency to get required services"""
    if inference_model is None:
        raise HTTPException(status_code=503, detail="Model not loaded")
    if churn_explainer is None:
        raise HTTPException(status_code=503, detail="Explainer service not initialized")
    return inference_model, churn_explainer


@router.post("/humanize", response_model=HumanizeResponse)
async def humanize_prediction(
    request: HumanizeRequest,
    username: str = Depends(auth_handler.auth_wrapper),
    services: tuple = Depends(get_services)
):
    """
    Generate human-readable explanation for churn prediction
    
    **🔒 Protected Endpoint - Requires JWT Authentication**
    
    Uses SHAP values and LLM (Google Gemini) to provide comprehensive,
    actionable insights about customer churn risk and retention strategies.
    
    **Authentication**: 
    - Login at `/auth/login` to get JWT token
    - Include token in Authorization header: `Bearer <your_token>`
    
    **Input**: Customer data in JSON format
    **Output**: 
    - Churn prediction and probability
    - AI-generated explanation with:
      1. Churn Risk Statement (compassionate assessment)
      2. Key Factors Analysis (SHAP-based insights)
      3. Retention Strategy (actionable recommendations)
    """
    try:
        model, explainer = services
        
        # Get prediction
        customer_data = request.model_dump()
        df = pd.DataFrame([customer_data])
        
        predictions, probabilities = model.predict(df)
        prediction = int(predictions[0])
        probability = float(probabilities[0])
        
        # Get preprocessed data for SHAP
        X_preprocessed = model.preprocess(df)
        
        # Generate explanation
        explanation = explainer.generate_explanation(
            customer_data=customer_data,
            prediction=prediction,
            probability=probability,
            X_preprocessed=X_preprocessed
        )
        
        from datetime import datetime
        
        return HumanizeResponse(
            customer_id=customer_data.get('customerID'),
            prediction=prediction,
            probability=probability,
            explanation=explanation,
            model_version=model.model_version,
            model_stage=model.model_stage,
            prediction_time=datetime.utcnow()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Explanation generation failed: {str(e)}")
