"""
Registers the training job with Prefect.
Run inside the training image (cwd = /app):  python deploy.py
No schedule here: the weekly orchestrator triggers this deployment.
"""
import os

from flow import trainingFlow

# Variables the job needs at run time; copied from this container's environment
jobEnvKeys = ["S3_ENDPOINT", "S3_ACCESS_KEY", "S3_SECRET_KEY", "S3_BUCKET",
              "MLFLOW_TRACKING_URI"]

if __name__ == "__main__":
    jobEnv = {key: os.environ[key] for key in jobEnvKeys if key in os.environ}
    trainingFlow.deploy(
        name="training",
        work_pool_name="docker-pool",
        image="setmaker-training:latest",
        build=False,
        push=False,
        job_variables={
            "image_pull_policy": "Never",          # use the locally built image
            "networks": ["setmaker_default"],      # reach seaweedfs/mlflow by service name
            "auto_remove": True,
            "env": jobEnv,
        },
    )
