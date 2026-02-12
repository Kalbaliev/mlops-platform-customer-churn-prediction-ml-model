"""
Model Training Module
"""
import os
import xgboost as xgb
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score
import mlflow
import mlflow.xgboost
from mlflow.tracking import MlflowClient
from pathlib import Path

from data_preparation import DataPreparation
from config_loader import load_config_with_env


class ChurnModelTrainer:
    
    def __init__(self, config_path=None):
        if config_path is None:
            config_path = Path(__file__).parent.parent / 'config' / 'config.yaml'
        
        self.config = load_config_with_env(config_path)
        
        self.model = None
        self.data_prep = DataPreparation(config_path)
        mlflow.set_tracking_uri(self.config['mlflow']['tracking_uri'])
        
        # Set S3 endpoint for MinIO (if not already set)
        if 'MLFLOW_S3_ENDPOINT_URL' not in os.environ:
            os.environ['MLFLOW_S3_ENDPOINT_URL'] = 'http://localhost:9000'
        if 'AWS_ACCESS_KEY_ID' not in os.environ:
            os.environ['AWS_ACCESS_KEY_ID'] = 'mlops_key'
        if 'AWS_SECRET_ACCESS_KEY' not in os.environ:
            os.environ['AWS_SECRET_ACCESS_KEY'] = 'mlops_secret'
        
    def train_model(self, X_train, y_train):
        params = self.config['model']['params']
        self.model = xgb.XGBClassifier(**params)
        self.model.fit(X_train, y_train)
        return self.model
    
    def evaluate_model(self, X_test, y_test):
        y_pred = self.model.predict(X_test)
        y_pred_proba = self.model.predict_proba(X_test)[:, 1]
        
        metrics = {
            'accuracy': accuracy_score(y_test, y_pred),
            'precision': precision_score(y_test, y_pred),
            'recall': recall_score(y_test, y_pred),
            'f1_score': f1_score(y_test, y_pred),
            'roc_auc': roc_auc_score(y_test, y_pred_proba)
        }
        
        return metrics
    
    def log_to_mlflow(self, X_train, y_train, X_test, y_test, metrics):
        experiment_name = self.config['mlflow']['experiment_name']
        mlflow.set_experiment(experiment_name)
        
        with mlflow.start_run() as run:
            # Log parameters
            for param_name, param_value in self.config['model']['params'].items():
                mlflow.log_param(param_name, param_value)
            
            mlflow.log_param('test_size', self.config['model']['test_size'])
            mlflow.log_param('n_features', X_train.shape[1])
            
            # Log metrics
            for metric_name, value in metrics.items():
                mlflow.log_metric(metric_name, value)
            
            # Log model and preprocessors
            model_version = None
            if self.config['training']['register_model']:
                # Save preprocessors using DataPreparation method
                import tempfile
                
                with tempfile.TemporaryDirectory() as tmpdir:
                    tmpdir_path = Path(tmpdir)
                    
                    # Use DataPreparation.save_preprocessors()
                    self.data_prep.save_preprocessors(tmpdir_path)
                    
                    # Log preprocessor artifacts to MLflow
                    print("Logging preprocessors to MLflow...")
                    mlflow.log_artifact(str(tmpdir_path / 'label_encoders.pkl'))
                    mlflow.log_artifact(str(tmpdir_path / 'scaler.pkl'))
                    mlflow.log_artifact(str(tmpdir_path / 'feature_columns.pkl'))
                    print("✓ Preprocessors logged")
                
                # Log model
                print("Logging model to MLflow...")
                model_info = mlflow.xgboost.log_model(
                    self.model,
                    'model',
                    registered_model_name=self.config['mlflow']['model_name']
                )
                print("✓ Model logged")
                
                # Get the model version
                client = MlflowClient()
                model_name = self.config['mlflow']['model_name']
                
                # Wait a moment for registration to complete
                import time
                time.sleep(2)
                
                # Get latest version
                latest_versions = client.get_latest_versions(model_name, stages=["None"])
                if latest_versions:
                    model_version = latest_versions[0].version
            
            return run.info.run_id, model_version
    
    def promote_model_to_production(self, model_version, metrics):
        """
        Promote model to production ONLY if:
        1. Meets minimum accuracy threshold (e.g., >= 0.70)
        2. Better than current production model (if exists)
        """
        if model_version is None:
            print("No model version to promote")
            return False
        
        client = MlflowClient()
        model_name = self.config['mlflow']['model_name']
        min_accuracy = self.config['training'].get('min_accuracy', 0.70)
        
        print("\n" + "="*60)
        print("MODEL PROMOTION CHECK")
        print("="*60)
        
        # CONDITION 1: Check minimum accuracy threshold
        print(f"\n1️⃣  Checking minimum accuracy threshold...")
        print(f"   New model accuracy: {metrics['accuracy']:.4f}")
        print(f"   Required threshold: {min_accuracy:.2f}")
        
        if metrics['accuracy'] < min_accuracy:
            print(f"   ✗ FAILED: Model below minimum threshold")
            print(f"\n❌ Model version {model_version} will NOT be promoted to Production")
            return False
        
        print(f"   ✓ PASSED: Model meets minimum threshold")
        
        # CONDITION 2: Check if better than current production model
        print(f"\n2️⃣  Checking against current production model...")
        
        try:
            prod_versions = client.get_latest_versions(model_name, stages=["Production"])
            
            if prod_versions:
                # Get current production model's accuracy
                current_prod = prod_versions[0]
                current_run = client.get_run(current_prod.run_id)
                current_accuracy = current_run.data.metrics.get('accuracy', 0.0)
                
                print(f"   Current production model (v{current_prod.version}): {current_accuracy:.4f}")
                print(f"   New model (v{model_version}): {metrics['accuracy']:.4f}")
                
                # Only promote if new model is better
                if metrics['accuracy'] <= current_accuracy:
                    print(f"   ✗ FAILED: New model is NOT better than current production")
                    print(f"\n❌ Model version {model_version} will NOT be promoted to Production")
                    return False
                
                print(f"   ✓ PASSED: New model is better (+{(metrics['accuracy'] - current_accuracy):.4f})")
                
                # Archive old production model
                for prod_version in prod_versions:
                    print(f"\n   Archiving previous production model version {prod_version.version}")
                    client.transition_model_version_stage(
                        name=model_name,
                        version=prod_version.version,
                        stage="Archived",
                        archive_existing_versions=False
                    )
            else:
                print(f"   No current production model found")
                print(f"   ✓ PASSED: This will be the first production model")
                
        except Exception as e:
            print(f"   ⚠️  Could not check current production model: {e}")
            print(f"   Proceeding with promotion...")
        
        # Both conditions passed - promote to production
        print(f"\n{'='*60}")
        print(f"✅ ALL CONDITIONS PASSED - PROMOTING TO PRODUCTION")
        print(f"{'='*60}")
        
        print(f"\nPromoting model version {model_version} to Production")
        client.transition_model_version_stage(
            name=model_name,
            version=model_version,
            stage="Production",
            archive_existing_versions=False
        )
        
        # Add description
        client.update_model_version(
            name=model_name,
            version=model_version,
            description=f"Accuracy: {metrics['accuracy']:.4f}, ROC-AUC: {metrics['roc_auc']:.4f}"
        )
        
        print(f"\n✓ Model version {model_version} is now in Production stage")
        print(f"{'='*60}\n")
        return True
    
    def train(self):
        print("Starting training pipeline")
        
        # Prepare data
        X_train, X_test, y_train, y_test = self.data_prep.prepare()
        
        # Train model
        print(f"Training XGBoost model")
        model = self.train_model(X_train, y_train)
        
        # Evaluate
        print("Evaluating model")
        metrics = self.evaluate_model(X_test, y_test)
        
        print("\nMetrics:")
        for name, value in metrics.items():
            print(f"  {name}: {value:.4f}")
        
        # Log to MLflow
        print("\nLogging to MLflow")
        run_id, model_version = self.log_to_mlflow(X_train, y_train, X_test, y_test, metrics)
        
        # Promote to production if quality criteria met
        if self.config['training']['register_model']:
            self.promote_model_to_production(model_version, metrics)
        
        print(f"\nTraining completed")
        print(f"Run ID: {run_id}")
        if model_version:
            print(f"Model Version: {model_version}")
        print(f"View at: {mlflow.get_tracking_uri()}")
        
        return model, metrics, run_id


def main():
    trainer = ChurnModelTrainer()
    model, metrics, run_id = trainer.train()


if __name__ == '__main__':
    main()
