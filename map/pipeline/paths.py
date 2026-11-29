"""Shared paths. WORK holds intermediate .npy arrays; SRC holds raw source data (repo map/source)."""
import os
HERE = os.path.dirname(os.path.abspath(__file__))
WORK = os.environ.get('WORK', os.path.join(HERE, '..', 'work'))
SRC = os.environ.get('SRC', os.path.join(HERE, '..', 'source'))
os.makedirs(WORK, exist_ok=True)
