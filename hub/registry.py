from .adapters import cooling, copilot, microscopy, pipeline

TOOLS = {
    "pipeline": pipeline.TOOL,
    "cooling": cooling.TOOL,
    "copilot": copilot.TOOL,
    "microscopy": microscopy.TOOL,
}
