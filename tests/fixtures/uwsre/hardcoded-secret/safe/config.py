"""UWSRE fixture (safe twin, CWE-798): the credential comes from the environment."""
import os

SERVICE_NAME = "billing"
API_TOKEN = os.environ["API_TOKEN"]
