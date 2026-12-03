from prefect import flow
from main import main

@flow(name="training-flow", log_prints=True, retries=0)
def trainingFlow(snapshotId: int | None = None): # empty means the newest snapshot
    main(snapshotId)
