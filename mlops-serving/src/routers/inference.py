"""
Inference router for churn prediction endpoints
"""
from fastapi import APIRouter, HTTPException, UploadFile, File, Depends, Request, BackgroundTasks
from sqlmodel import Session
import pandas as pd
import io

from database import get_db
from models import ChurnRequest, ChurnResponse, BatchChurnResponse
from services import save_single_prediction, save_batch_predictions

router = APIRouter(prefix="/api/v1/inference", tags=["Inference"])

# Global reference to inference model (set by main.py)
inference_model = None


def get_inference_model():
    """Dependency to get inference model"""
    if inference_model is None:
        raise HTTPException(status_code=503, detail="Model not loaded")
    return inference_model


@router.post("/single", response_model=ChurnResponse)
async def predict_single(
    request: ChurnRequest,
    background_tasks: BackgroundTasks,
    client_request: Request,
    db: Session = Depends(get_db),
    model = Depends(get_inference_model)
):
    """
    Single customer churn prediction
    
    Accepts JSON input with customer features and returns prediction with probability.
    Saves result to database asynchronously in background.
    
    **Input**: Customer data in JSON format
    **Output**: Churn prediction (0/1), probability, model version
    """
    try:
        customer_data = request.model_dump()
        df = pd.DataFrame([customer_data])
        
        predictions, probabilities = model.predict(df)
        prediction = int(predictions[0])
        probability = float(probabilities[0])
        
        client_ip = client_request.client.host
        
        # Save to database in background (service creates its own session)
        background_tasks.add_task(
            save_single_prediction,
            customer_data=customer_data,
            prediction=prediction,
            probability=probability,
            model_version=model.model_version,
            model_stage=model.model_stage,
            client_ip=client_ip
        )
        
        from datetime import datetime
        
        return ChurnResponse(
            customer_id=customer_data.get('customerID'),
            prediction=prediction,
            probability=probability,
            model_version=model.model_version,
            model_stage=model.model_stage,
            prediction_time=datetime.utcnow(),
            message="Prediction successful"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction failed: {str(e)}")


@router.post("/batch", response_model=BatchChurnResponse)
async def predict_batch(
    file: UploadFile = File(...),
    background_tasks: BackgroundTasks = None,
    client_request: Request = None,
    db: Session = Depends(get_db),
    model = Depends(get_inference_model)
):
    """
    Batch churn prediction from CSV file
    
    Accepts CSV file with multiple customers and returns predictions with statistics.
    Saves all results to database asynchronously in background.
    
    **Input**: CSV file with customer data
    **Output**: Batch statistics, model version
    """
    try:
        if not file.filename.endswith('.csv'):
            raise HTTPException(status_code=400, detail="File must be CSV format")
        
        contents = await file.read()
        df = pd.read_csv(io.BytesIO(contents))
        
        total_records = len(df)
        predictions, probabilities = model.predict(df)
        scored_records = len(predictions)
        
        client_ip = client_request.client.host
        
        # Save to database in background (service creates its own session)
        background_tasks.add_task(
            save_batch_predictions,
            df=df,
            predictions=predictions,
            probabilities=probabilities,
            model_version=model.model_version,
            model_stage=model.model_stage,
            client_ip=client_ip
        )
        
        return BatchChurnResponse(
            total_records=total_records,
            scored_records=scored_records,
            saved_to_db=scored_records,
            model_version=model.model_version,
            model_stage=model.model_stage,
            message=f"Successfully scored {scored_records} records"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Batch prediction failed: {str(e)}")
