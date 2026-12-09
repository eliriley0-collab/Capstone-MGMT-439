"""Read-only history and documentation audit. Reports locations without printing secret values."""
import concurrent.futures
import re
import subprocess
import sys
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

def git(*args):
    return subprocess.check_output(["git", *args], text=True)

credentials = re.compile(
    rb"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----|(?:AKIA|ASIA)[A-Z0-9]{16}|"
    rb"gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|"
    rb"(?:sk-(?:proj-)?|xox[baprs]-)[A-Za-z0-9_-]{20,}|"
    rb"(?im:^[ \t]*(?:GENAI_API_KEY|OPENAI_API_KEY|AWS_SECRET_ACCESS_KEY|PASSWORD|ACCESS_TOKEN)"
    rb"[ \t]*=[ \t]*[\"']?[A-Za-z0-9_.+/=-]{12,}[\"']?[ \t]*$)"
)
if "--links" not in sys.argv:
    commits = git("rev-list", "--all").splitlines()
    paths = {}
    for commit in commits:
        for line in git("ls-tree", "-r", commit).splitlines():
            item, path = line.split("\t", 1)
            paths.setdefault(item.split()[2], set()).add(path)
    findings = set()
    restricted = set()
    for blob, names in paths.items():
        content = subprocess.check_output(["git", "cat-file", "blob", blob])
        if credentials.search(content):
            findings.update(names)
        restricted.update(name for name in names if name.startswith((
            "data/", ".venv/", ".env.")) and name != ".env.example")
        restricted.update(name for name in names if name == ".env" or Path(name).suffix.lower() in {
            ".csv", ".parquet", ".xlsx", ".feather", ".zip", ".pem", ".key", ".pickle", ".pkl"})
    print(f"Reachable Git audit: {len(commits)} commits, {len(paths)} unique blobs")
    print("Credential-pattern locations:", sorted(findings))
    print("Restricted-data or secret-file path candidates:", sorted(restricted))
    print("Ignore rules:", git("check-ignore", ".env", "data/vendor.csv", ".streamlit/secrets.toml").splitlines())
    for name in ("visible-output.json", "locked-reserve-90-output.json"):
        import json
        data = json.loads(Path(name).read_text())
        print(f"{name}: result fields {sorted(data)}")
    for path in map(Path, git("ls-files", "*.md").splitlines()):
        body = path.read_text()
        for dest in re.findall(r"\]\(([^)\s]+)\)", body):
            if "://" in dest:
                continue
            target, _, fragment = dest.partition("#")
            resolved = path.parent / target if target else path
            status = "present" if resolved.exists() else "missing"
            if resolved.suffix == ".md" and resolved.is_file() and fragment:
                heading_slugs = {re.sub(r"[^\w -]", "", h.lower()).replace(" ", "-")
                                 for h in re.findall(r"^#+ (.+)$", resolved.read_text(), re.M)}
                if fragment not in heading_slugs:
                    status = "missing anchor"
            print(f"Local link {status}: {path} -> {dest}")
else:
    paths = git("ls-files", "*.md", "*.py", "holdings.json").splitlines()
    urls = set()
    for path in paths:
        for url in re.findall(r'https://[^\s\"\'<>\x60)]+', Path(path).read_text()):
            if "genai.rcac.purdue.edu/api" not in url and "example.com" not in url:
                urls.add(url.rstrip(".,"))
    def probe(url):
        try:
            with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0 AEGIS documentation check"}), timeout=12) as response:
                if "fund-docs.vanguard.com" in url or "factsheet-us-en-" in url:
                    detail = response.headers.get("Content-Type", "")
                else:
                    detail = ""
                return f"HTTP {response.status} {url} {detail}".rstrip()
        except HTTPError as exc:
            return f"HTTP {exc.code} {url}"
        except OSError as exc:
            return f"Unverified ({exc.__class__.__name__}) {url}"
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
        print("\n".join(pool.map(probe, sorted(urls))))
