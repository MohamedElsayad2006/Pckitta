"""Persist guide.json to the repo so it survives Streamlit Cloud restarts."""
import base64
import requests

def push(content: str, cfg, path="data/guide.json"):
    url = f"https://api.github.com/repos/{cfg['GITHUB_REPO']}/contents/{path}"
    head = {"Authorization": f"Bearer {cfg['GITHUB_TOKEN']}", "Accept": "application/vnd.github+json"}
    branch = cfg["GITHUB_BRANCH"]
    old = requests.get(url, headers=head, params={"ref": branch}, timeout=30)
    body = {"message": "Update user guide index", "branch": branch,
            "content": base64.b64encode(content.encode()).decode()}
    if old.status_code == 200:
        body["sha"] = old.json()["sha"]
    elif old.status_code != 404:
        old.raise_for_status()
    requests.put(url, headers=head, json=body, timeout=30).raise_for_status()
