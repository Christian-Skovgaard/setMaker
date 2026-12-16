import sys
from pathlib import Path

# the docker image gets features.py and streamFactory.py copied in; here we point at them.
# appended, so serving's own main.py wins over featureEnginering's
sys.path.append(str(Path(__file__).parents[2] / "featureEnginering"))
