from prefect import flow
from main import main

@flow(name="labeling-flow", log_prints=True, retries=0)
def labeling_flow():
    main()

# flow kept in a different file for easy main.py debugging
