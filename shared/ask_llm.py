"""One question to somebody who did not make the thing: a new conversation or a subagent of any AI.

ask(...) writes the question into a file next to the answer and says who has to read it. Run the same command again: it takes the answer.
By itself: "reviewer_command" in engine_state.json, for example ["claude", "-p", "{prompt}", "--permission-mode", "acceptEdits"].
"""
import json, os, subprocess, time
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(f):
    try:
        with open(f, encoding="utf-8-sig") as h:
            return json.load(h)
    except (OSError, ValueError):
        return None


def ask(channel, title, prompt, answer, wait_min=10, model=None):
    """The JSON answer, or None (nobody has answered yet: never count that as a yes)."""
    question = os.path.splitext(os.path.abspath(answer))[0] + "_question.txt"
    text = f"{title}\n\n{prompt}\n"
    try:
        with open(question, encoding="utf-8") as f:
            same = f.read() == text
    except OSError:
        same = False
    if same and os.path.exists(answer) and os.path.getmtime(answer) >= os.path.getmtime(question) and load(answer) is not None:
        return load(answer)
    if os.path.exists(answer):
        os.remove(answer)                                   # an answer to an older question
    os.makedirs(os.path.dirname(question), exist_ok=True)
    with open(question, "w", encoding="utf-8") as f:
        f.write(text)
    cmd = (load(os.path.join(ROOT, "engine_state.json")) or {}).get("reviewer_command")
    if cmd:
        try:
            subprocess.run([c.replace("{prompt}", prompt) for c in cmd], cwd=os.path.dirname(question), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=wait_min * 60)
        except (OSError, subprocess.TimeoutExpired) as e:
            print("the reviewer did not start or was too slow:", e)
        if load(answer) is not None:
            return load(answer)
    print(f"A SECOND PAIR OF EYES IS NEEDED. Give this file to a new conversation or a subagent that knows nothing else:\n  {question}\nIt writes {answer}. Then run the same command again. Do not answer it yourself.")
    return None
