"""
MLOps Churn Prediction Serving API - Main Application
"""
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import pandas as pd
import yaml
import shap
from sqlalchemy import create_engine, text
import signal
import sys

from inference import ModelInference
from drift_detection import DriftDetector
from database import create_db_and_tables
from services import ChurnExplainer

# Import routers
from routers import inference, explainability, monitoring, auth_router

# Initialize FastAPI app
app = FastAPI(
    title="MLOps Churn Prediction API",
    description="Production ML serving with inference, drift detection, and explainability",
    version="2.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Load configuration
config_path = Path(__file__).parent.parent / 'config' / 'config.yaml'
with open(config_path, 'r') as f:
    config = yaml.safe_load(f)

# Initialize database
create_db_and_tables()

# Global service instances
_inference_model = None
_drift_detector = None
_reference_data = None
_churn_explainer = None


def load_reference_data_from_postgres():
    """Load training data from PostgreSQL for drift detection"""
    try:
        db_config = config['database']
        connection_string = (
            f"postgresql://{db_config['user']}:{db_config['password']}"
            f"@{db_config['host']}:{db_config['port']}/{db_config['database']}"
        )
        engine = create_engine(connection_string)
        
        query = text(f"SELECT * FROM {db_config['table']}")
        with engine.connect() as conn:
            df = pd.read_sql(query, conn)
        
        engine.dispose()
        
        print(f"Loaded {len(df)} records from PostgreSQL as reference data")
        
        # Clean and preprocess
        df = df.drop(['customer_id', 'created_at'], axis=1, errors='ignore')
        target_col = config.get('features', {}).get('target', 'churn')
        if target_col in df.columns:
            df = df.drop([target_col], axis=1)
        
        reference_data = _inference_model.preprocess(df)
        return reference_data
        
    except Exception as e:
        print(f"Error loading reference data from PostgreSQL: {e}")
        raise


@app.on_event("startup")
async def startup():
    """Initialize all services on startup"""
    global _inference_model, _drift_detector, _reference_data, _churn_explainer
    
    try:
        print("\nStarting MLOps Serving API v2.0...")
        print("=" * 60)
        
        # Initialize model
        print("\n[1/5] Loading ML model...")
        _inference_model = ModelInference(config_path)
        _inference_model.load_model_and_preprocessors()
        print(f"Model: {_inference_model.model_name}/{_inference_model.model_stage}")
        print(f"Version: {_inference_model.model_version}")
        
        # Initialize drift detector
        print("\n[2/5] Initializing drift detector...")
        _drift_detector = DriftDetector(config_path)
        print("Drift detector ready")
        
        # Load reference data
        print("\n[3/5] Loading reference data from PostgreSQL...")
        _reference_data = load_reference_data_from_postgres()
        print(f"Reference data shape: {_reference_data.shape}")
        
        # Initialize SHAP explainer
        print("\n[4/5] Initializing SHAP explainer...")
        sample_data = _reference_data.sample(min(100, len(_reference_data)), random_state=42)
        shap_explainer = shap.TreeExplainer(_inference_model.model, sample_data)
        print("SHAP explainer initialized")
        
        # Initialize churn explainer service
        print("\n[5/5] Initializing LLM-powered explainer...")
        _churn_explainer = ChurnExplainer(shap_explainer, _inference_model.feature_columns)
        print("Churn explainer service ready")
        
        # Set global references for routers
        inference.inference_model = _inference_model
        explainability.inference_model = _inference_model
        explainability.churn_explainer = _churn_explainer
        monitoring.inference_model = _inference_model
        monitoring.drift_detector = _drift_detector
        monitoring.reference_data = _reference_data
        
        print("\n" + "=" * 60)
        print("All services initialized successfully!")
        print("API Documentation: http://localhost:8000/docs")
        print("=" * 60 + "\n")
        
    except Exception as e:
        print(f"\nStartup failed!: {e}")
        raise


# Include routers
app.include_router(auth_router.router)
app.include_router(inference.router)
app.include_router(explainability.router)
app.include_router(monitoring.router)


@app.get("/", tags=["General"])
async def root():
    """API root endpoint with service information"""
    return {
        "message": "MLOps Churn Prediction API v2.0",
        "status": "running",
        "model": {
            "name": _inference_model.model_name if _inference_model else "Not loaded",
            "stage": _inference_model.model_stage if _inference_model else "Not loaded",
            "version": _inference_model.model_version if _inference_model else "Not loaded"
        },
        "endpoints": {
            "documentation": "/docs",
            "authentication": {
                "login": "/auth/login",
                "register": "/auth/register",
                "verify": "/auth/verify"
            },
            "inference": {
                "single": "/api/v1/inference/single",
                "batch": "/api/v1/inference/batch"
            },
            "explainability": {
                "humanize": "/api/v1/explainability/humanize (Auth Required)"
            },
            "monitoring": {
                "drift_check": "/api/v1/monitoring/drift/check",
                "health": "/api/v1/monitoring/health"
            }
        },
        "features": [
            "Single & Batch Churn Prediction",
            "SHAP-based Model Explainability",
            "LLM-powered Human Explanations (Gemini)",
            "Data Drift Detection",
            "JWT Authentication for Premium Features",
            "PostgreSQL Integration",
            "Async Background Tasks"
        ]
    }


@app.get("/health", tags=["General"])
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "version": "2.0.0",
        "services": {
            "model": _inference_model is not None,
            "drift_detector": _drift_detector is not None,
            "reference_data": _reference_data is not None,
            "explainer": _churn_explainer is not None
        }
    }


@app.on_event("shutdown")
async def shutdown_event():
    """Graceful shutdown handler"""
    print("Shutting down gracefully...")


def signal_handler(signum, frame):
    """Handle shutdown signals"""
    print(f"Received signal {signum}, initiating graceful shutdown...")
    sys.exit(0)


# Register signal handlers
signal.signal(signal.SIGTERM, signal_handler)
signal.signal(signal.SIGINT, signal_handler)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
