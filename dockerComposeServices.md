# DB's
## postgresDB
Holds two databases: `rawData` (the raw unfiltered data, catalouged based on snapshot_id) and `mlflow` (MLflow run metadata).
PostgreSQL db.
## s3DataStore
seaweedfs is an opensource datastore that uses the s3 protocol
# Util
## prefect worker
intended for horizontal scalebility with the ability to add more, here we only use one because of it's ability to start and stop containers after one another as required by our pipelines.
works as a docker socket

# Pipelines
## deployIngest / deployLabeling / deployFeatures / deployWeeklyFlow
One-shot containers that register a Prefect deployment with the server and exit. Each builds its own image (`setmaker-ingest`, `-labeling`, `-features`, `-weekly`), which the worker starts as a fresh container for every run (`image_pull_policy: Never`). They copy their DB and S3 env into the job, since flow containers do not inherit compose's environment.
## prefectServer
API, UI and scheduler. Stores deployments and run state, and never runs your code.
