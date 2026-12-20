from scholar import explain, learning_path, novelty, quiz, related_work
from scholar.common import ScholarError
from scholar.render import RENDERERS

TOOLS = {
    "novelty": novelty.run,
    "learning_path": learning_path.run,
    "explain": explain.run,
    "quiz": quiz.run,
    "related_work": related_work.run,
}

LABELS = {
    "novelty": "Novelty check",
    "learning_path": "Learning path",
    "explain": "Explain paper",
    "quiz": "Quiz",
    "related_work": "Related work",
}


def run_tool(tool, text, options=None):
    runner = TOOLS.get(tool)
    if runner is None:
        raise ScholarError("Unknown tool.")
    data = runner(text, options or {})
    data["tool"] = tool
    data["markdown"] = RENDERERS[tool](data)
    return data
