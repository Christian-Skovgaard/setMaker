"""
Registers the labeling job with Prefect.
Run inside the labeling image (cwd = /app):  python deploy.py
No schedule here: the weekly orchestrator triggers this deployment.
"""
import os

from flow import labeling_flow

# Variables the job needs at run time; copied from this container's environment
JOB_ENV_KEYS = ["DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD",
                "S3_ENDPOINT", "S3_ACCESS_KEY", "S3_SECRET_KEY", "S3_BUCKET"]

if __name__ == "__main__":
    labeling_flow.deploy(
        name="labeling",
        work_pool_name="docker-pool",
        image="setmaker-labeling:latest",
        build=False,
        push=False,
        job_variables={
            "image_pull_policy": "Never",          # use the locally built image
            "networks": ["setmaker_default"],      # reach postgres/seaweedfs by service name
            "auto_remove": True,
            "env": {k: os.environ[k] for k in JOB_ENV_KEYS if k in os.environ},
        },
    )
