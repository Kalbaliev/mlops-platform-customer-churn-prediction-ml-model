"""
Monitoring router for drift detection and model health
"""
from fastapi import APIRouter, HTTPException, UploadFile, File
import pandas as pd
import io
import requests
import os

router = APIRouter(prefix="/api/v1/monitoring", tags=["Monitoring"])

# Global references (set by main.py)
inference_model = None
drift_detector = None
reference_data = None


def get_monitoring_services():
    """Dependency to get monitoring services"""
    if inference_model is None:
        raise HTTPException(status_code=503, detail="Model not loaded")
    if drift_detector is None:
        raise HTTPException(status_code=503, detail="Drift detector not initialized")
    if reference_data is None:
        raise HTTPException(status_code=503, detail="Reference data not loaded")
    return inference_model, drift_detector, reference_data


def trigger_retraining_pipeline():
    """
    Trigger Jenkins retraining pipeline with CSRF protection
    """
    try:
        jenkins_url = os.getenv("JENKINS_URL", "http://172.28.0.6:8080")
        jenkins_user = os.getenv("JENKINS_USER", "admin")
        jenkins_token = os.getenv("JENKINS_TOKEN", "")
        job_path = os.getenv("JENKINS_TRAINING_JOB", "mlops-ci-cd/mlops-training/main")
        
        # Build trigger URL - convert path to Jenkins URL format
        # Example: "mlops-ci-cd/mlops-training/main" -> "/job/mlops-ci-cd/job/mlops-training/job/main"
        job_parts = job_path.split('/')
        jenkins_path = '/job/'.join(job_parts)
        trigger_url = f"{jenkins_url}/job/{jenkins_path}/build"
        
        print(f"Triggering Jenkins job: {trigger_url}")
        
        # Check if token is set
        if not jenkins_token:
            return {
                "status": "error", 
                "message": "Jenkins token not configured. Set JENKINS_TOKEN environment variable."
            }
        
        # Get CSRF crumb for authentication
        crumb_url = f"{jenkins_url}/crumbIssuer/api/json"
        headers = {}
        
        try:
            crumb_response = requests.get(
                crumb_url,
                auth=(jenkins_user, jenkins_token),
                timeout=5
            )
            if crumb_response.status_code == 200:
                crumb_data = crumb_response.json()
                headers[crumb_data['crumbRequestField']] = crumb_data['crumb']
                print(f"CSRF crumb obtained")
            else:
                print(f"Could not get CSRF crumb: {crumb_response.status_code}")
        except Exception as e:
            print(f"CSRF crumb request failed: {str(e)}")
        
        # Trigger the build
        response = requests.post(
            trigger_url,
            auth=(jenkins_user, jenkins_token),
            headers=headers,
            timeout=10
        )
        
        print(f"Jenkins response: {response.status_code}")
        
        if response.status_code in [200, 201]:
            return {
                "status": "success", 
                "message": "Retraining pipeline triggered",
                "jenkins_url": trigger_url
            }
        elif response.status_code == 404:
            return {
                "status": "failed", 
                "message": f"Jenkins job not found.",
                "jenkins_url": trigger_url
            }
        elif response.status_code == 403:
            return {
                "status": "failed", 
                "message": "CSRF protection or authentication failed. Check Jenkins token.",
                "jenkins_url": trigger_url,
                "response_text": response.text[:200]
            }
        else:
            return {
                "status": "failed", 
                "message": f"Failed to trigger pipeline: HTTP {response.status_code}",
                "jenkins_url": trigger_url,
                "response_text": response.text[:200]
            }
            
    except Exception as e:
        return {
            "status": "error", 
            "message": f"Error triggering pipeline: {str(e)}"
        }


@router.post("/drift/check")
async def check_drift(file: UploadFile = File(...)):
    """
    Check for data drift between reference and current data
    
    Compares uploaded CSV against training data distribution using statistical tests.
    Detects distribution shifts that might affect model performance.
    
    **Input**: CSV file with current customer data
    **Output**: Drift report with statistical analysis
    """
    try:
        model, detector, ref_data = get_monitoring_services()
        
        if not file.filename.endswith('.csv'):
            raise HTTPException(status_code=400, detail="File must be CSV format")
        
        contents = await file.read()
        current_df = pd.read_csv(io.BytesIO(contents))
        
        # Preprocess current data
        current_data = model.preprocess(current_df)
        
        # Detect drift (returns tuple: has_drift, drift_score, report)
        has_drift, drift_score, drift_report = detector.detect_drift(ref_data, current_data)
        
        # Add drift detection result to report
        drift_report["drift_detected"] = has_drift
        
        # Trigger retraining if drift detected
        if has_drift:
            retraining_result = trigger_retraining_pipeline()
            drift_report["retraining_triggered"] = retraining_result
        
        return drift_report
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Drift detection failed: {str(e)}")


@router.get("/health")
async def model_health():
    """
    Get model and service health status
    
    Returns information about loaded models, versions, and service availability.
    """
    return {
        "status": "healthy",
        "services": {
            "model": {
                "loaded": inference_model is not None,
                "name": inference_model.model_name if inference_model else None,
                "version": inference_model.model_version if inference_model else None,
                "stage": inference_model.model_stage if inference_model else None
            },
            "drift_detector": {
                "loaded": drift_detector is not None
            },
            "reference_data": {
                "loaded": reference_data is not None,
                "shape": reference_data.shape if reference_data is not None else None
            }
        }
    }
