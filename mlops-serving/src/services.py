"""
Service layer for business logic and database operations
"""
import pandas as pd
import shap
import os
import yaml
from pathlib import Path
from datetime import datetime
from sqlmodel import Session
from langchain_google_genai import ChatGoogleGenerativeAI

from models import ChurnPrediction, ChurnExplanation
from database import engine


def _to_float(x, default=0.0):
    """Coerce value to float; empty/whitespace/NaN -> default."""
    if x is None or (isinstance(x, str) and not str(x).strip()):
        return default
    try:
        if pd.isna(x):
            return default
        v = float(x)
        return default if pd.isna(v) else v
    except (TypeError, ValueError):
        return default


def _to_int(x, default=0):
    """Coerce value to int; empty/whitespace/NaN -> default."""
    if x is None or (isinstance(x, str) and not str(x).strip()):
        return default
    try:
        if pd.isna(x):
            return default
        return int(float(x))
    except (TypeError, ValueError):
        return default

# Load prompts configuration
PROMPTS_PATH = Path(__file__).parent.parent / "config" / "prompts.yaml"
with open(PROMPTS_PATH, 'r') as f:
    prompts_config = yaml.safe_load(f)


def save_single_prediction(
    customer_data: dict,
    prediction: int,
    probability: float,
    model_version: str,
    model_stage: str,
    client_ip: str,
    db: Session = None
):
    """Save single prediction to database. Uses own session if db is None (e.g. in background task)."""
    own_session = db is None
    if own_session:
        db = Session(engine)
    try:
        new_prediction = ChurnPrediction(
            customer_id=customer_data.get('customerID'),
            gender=str(customer_data.get('gender', '')),
            senior_citizen=_to_int(customer_data.get('SeniorCitizen'), 0),
            partner=str(customer_data.get('Partner', '')),
            dependents=str(customer_data.get('Dependents', '')),
            tenure=_to_int(customer_data.get('tenure'), 0),
            phone_service=str(customer_data.get('PhoneService', '')),
            multiple_lines=str(customer_data.get('MultipleLines', '')),
            internet_service=str(customer_data.get('InternetService', '')),
            online_security=str(customer_data.get('OnlineSecurity', '')),
            online_backup=str(customer_data.get('OnlineBackup', '')),
            device_protection=str(customer_data.get('DeviceProtection', '')),
            tech_support=str(customer_data.get('TechSupport', '')),
            streaming_tv=str(customer_data.get('StreamingTV', '')),
            streaming_movies=str(customer_data.get('StreamingMovies', '')),
            contract=str(customer_data.get('Contract', '')),
            paperless_billing=str(customer_data.get('PaperlessBilling', '')),
            payment_method=str(customer_data.get('PaymentMethod', '')),
            monthly_charges=_to_float(customer_data.get('MonthlyCharges'), 0.0),
            total_charges=_to_float(customer_data.get('TotalCharges'), 0.0),
            prediction=prediction,
            probability=probability,
            model_version=model_version,
            model_stage=model_stage,
            client_ip=client_ip
        )
        db.add(new_prediction)
        db.commit()
        db.refresh(new_prediction)
    except Exception as e:
        db.rollback()
        print(f"Error saving to DB: {e}")
    finally:
        if own_session:
            db.close()


def save_batch_predictions(
    df: pd.DataFrame,
    predictions: list,
    probabilities: list,
    model_version: str,
    model_stage: str,
    client_ip: str,
    db: Session = None
) -> int:
    """Save batch predictions to database. Uses own session if db is None (e.g. in background task)."""
    own_session = db is None
    if own_session:
        db = Session(engine)
    saved_count = 0
    try:
        for idx, row in df.iterrows():
            new_prediction = ChurnPrediction(
                customer_id=row.get('customerID') if pd.notna(row.get('customerID')) else None,
                gender=str(row.get('gender', '')),
                senior_citizen=_to_int(row.get('SeniorCitizen'), 0),
                partner=str(row.get('Partner', '')),
                dependents=str(row.get('Dependents', '')),
                tenure=_to_int(row.get('tenure'), 0),
                phone_service=str(row.get('PhoneService', '')),
                multiple_lines=str(row.get('MultipleLines', '')),
                internet_service=str(row.get('InternetService', '')),
                online_security=str(row.get('OnlineSecurity', '')),
                online_backup=str(row.get('OnlineBackup', '')),
                device_protection=str(row.get('DeviceProtection', '')),
                tech_support=str(row.get('TechSupport', '')),
                streaming_tv=str(row.get('StreamingTV', '')),
                streaming_movies=str(row.get('StreamingMovies', '')),
                contract=str(row.get('Contract', '')),
                paperless_billing=str(row.get('PaperlessBilling', '')),
                payment_method=str(row.get('PaymentMethod', '')),
                monthly_charges=_to_float(row.get('MonthlyCharges'), 0.0),
                total_charges=_to_float(row.get('TotalCharges'), 0.0),
                prediction=int(predictions[idx]),
                probability=float(probabilities[idx]),
                model_version=model_version,
                model_stage=model_stage,
                client_ip=client_ip
            )
            db.add(new_prediction)
            saved_count += 1
        db.commit()
    except Exception as e:
        db.rollback()
        print(f"Error saving batch to DB: {e}")
        raise
    finally:
        if own_session:
            db.close()
    return saved_count


class ChurnExplainer:
    """Service for generating human-readable churn explanations using LLM and SHAP"""
    
    def __init__(self, shap_explainer, feature_columns):
        self.shap_explainer = shap_explainer
        self.feature_columns = feature_columns
        self.llm = None
    
    def initialize_llm(self):
        """Initialize Gemini LLM with structured output"""
        api_key = os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise ValueError("GOOGLE_API_KEY not found in environment variables")
        
        llm_config = prompts_config.get('llm_config', {})
        
        llm = ChatGoogleGenerativeAI(
            model=llm_config.get('model', 'gemini-2.0-flash-exp'),
            google_api_key=api_key,
            temperature=llm_config.get('temperature', 0.7)
        )
        
        self.llm = llm.with_structured_output(ChurnExplanation)
        return self.llm
    
    def get_feature_importance(self, X_preprocessed, customer_data: dict, top_n: int = 3):
        """Calculate SHAP values and get top important features"""
        shap_values = self.shap_explainer.shap_values(X_preprocessed)
        
        if isinstance(shap_values, list):
            shap_values = shap_values[1]
        
        feature_importance = pd.DataFrame({
            'feature': self.feature_columns,
            'shap_value': shap_values[0],
            'abs_shap': abs(shap_values[0])
        }).sort_values('abs_shap', ascending=False)
        
        top_features = feature_importance.head(top_n)
        feature_details = []
        
        for _, row in top_features.iterrows():
            feature_name = row['feature']
            shap_val = row['shap_value']
            
            original_value = self._find_original_value(feature_name, customer_data)
            impact = "increases" if shap_val > 0 else "decreases"
            feature_details.append({
                'name': feature_name,
                'value': original_value,
                'impact': impact,
                'shap_value': shap_val
            })
        
        return feature_details
    
    def _find_original_value(self, feature_name: str, customer_data: dict):
        """Find original feature value from customer data"""
        for key, value in customer_data.items():
            if key.lower().replace('_', '').replace(' ', '') == feature_name.lower().replace('_', '').replace(' ', ''):
                return value
        return "Unknown"
    
    def generate_explanation(
        self,
        customer_data: dict,
        prediction: int,
        probability: float,
        X_preprocessed,
    ) -> ChurnExplanation:
        """Generate human-readable explanation using LLM and SHAP"""
        
        if self.llm is None:
            self.initialize_llm()
        
        # Get SHAP feature importance
        feature_details = self.get_feature_importance(X_preprocessed, customer_data)
        
        # Build comprehensive prompt from template
        churn_status = "WILL CHURN" if prediction == 1 else "WILL STAY"
        risk_level = "HIGH" if probability > 0.7 else "MODERATE" if probability > 0.4 else "LOW"
        
        # Calculate customer lifetime value indicators
        tenure = customer_data.get('tenure', 0)
        total_charges = customer_data.get('TotalCharges', 0)
        monthly_charges = customer_data.get('MonthlyCharges', 0)
        avg_monthly = total_charges / max(tenure, 1)
        
        # Format SHAP factors
        shap_factors = '\n'.join(
            f'{i+1}. **{f["name"]}** = {f["value"]} → This {f["impact"]} churn risk (SHAP impact: {f["shap_value"]:.3f})' 
            for i, f in enumerate(feature_details)
        )
        
        # Build prompt from template
        prompt_template = prompts_config['humanize_prompt_template']
        prompt = prompt_template.format(
            customer_id=customer_data.get('customerID', 'N/A'),
            churn_status=churn_status,
            probability=f"{probability:.1%}",
            risk_level=f"{risk_level} RISK",
            tenure=tenure,
            total_charges=f"{total_charges:.2f}",
            monthly_charges=f"{monthly_charges:.2f}",
            avg_monthly=f"{avg_monthly:.2f}",
            age_group='Senior (65+)' if customer_data.get('SeniorCitizen') == 1 else 'Adult (under 65)',
            gender=customer_data.get('gender'),
            living_situation='Lives with partner' if customer_data.get('Partner') == 'Yes' else 'Lives alone',
            dependent_status='Has dependents' if customer_data.get('Dependents') == 'Yes' else 'No dependents',
            payment_method=customer_data.get('PaymentMethod'),
            billing_type='Paperless' if customer_data.get('PaperlessBilling') == 'Yes' else 'Paper billing',
            contract=customer_data.get('Contract'),
            internet_service=customer_data.get('InternetService'),
            phone_service=customer_data.get('PhoneService'),
            multiple_lines=' with multiple lines' if customer_data.get('MultipleLines') == 'Yes' else '',
            online_security=customer_data.get('OnlineSecurity'),
            online_backup=customer_data.get('OnlineBackup'),
            device_protection=customer_data.get('DeviceProtection'),
            tech_support=customer_data.get('TechSupport'),
            streaming_tv=customer_data.get('StreamingTV'),
            streaming_movies=customer_data.get('StreamingMovies'),
            shap_factors=shap_factors
        )
        
        try:
            explanation = self.llm.invoke(prompt)
            return explanation
        except Exception as e:
            print(f"LLM failed: {e}")
            return self._generate_fallback_explanation(
                customer_data, prediction, probability, feature_details
            )
    
    def _generate_fallback_explanation(
        self,
        customer_data: dict,
        prediction: int,
        probability: float,
        feature_details: list
    ) -> ChurnExplanation:
        """Generate fallback explanation if LLM fails"""
        
        fallback_templates = prompts_config.get('fallback_templates', {})
        
        churn_status = "high risk of churning" if prediction == 1 else "likely to remain a loyal customer"
        factors = ', '.join([f"{f['name']} ({f['impact']} risk)" for f in feature_details])
        
        tenure = customer_data.get('tenure', 0)
        total_charges = customer_data.get('TotalCharges', 0)
        monthly_charges = customer_data.get('MonthlyCharges', 0)
        discounted_monthly = monthly_charges * 0.82
        
        churn_statement = fallback_templates.get('churn_statement', '').format(
            churn_status=churn_status,
            probability=f"{probability:.0%}",
            tenure=tenure,
            total_charges=f"{total_charges:.2f}"
        )
        
        key_factors_summary = fallback_templates.get('key_factors_summary', '').format(
            factors=factors,
            contract=customer_data.get('Contract'),
            monthly_charges=f"{monthly_charges:.2f}",
            online_security=customer_data.get('OnlineSecurity')
        )
        
        recommended_action = fallback_templates.get('recommended_action', '').format(
            monthly_charges=f"{monthly_charges:.2f}",
            discounted_monthly=f"{discounted_monthly:.2f}"
        )
        
        return ChurnExplanation(
            churn_statement=churn_statement,
            key_factors_summary=key_factors_summary,
            recommended_action=recommended_action
        )
