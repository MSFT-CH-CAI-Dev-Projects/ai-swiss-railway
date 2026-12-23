"""Azure AI Demo Hub for Swiss Railways API."""

import os

# Agent Framework reads these at import time. The hub sends no user-agent or
# feature telemetry (decision 0011); importing the agent also disables its
# OpenTelemetry instrumentation.
os.environ["AGENT_FRAMEWORK_USER_AGENT_DISABLED"] = "true"
os.environ["AGENT_FRAMEWORK_FEATURE_MASK_DISABLED"] = "true"
