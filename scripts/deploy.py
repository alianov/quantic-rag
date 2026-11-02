#!/usr/bin/env python3
"""Deploy a clean committed snapshot through IAP; retain the previous app image."""
import argparse
import json
from pathlib import Path
import re
import shlex
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def require_ci(revision):
    runs = json.loads(subprocess.check_output([
        "gh", "run", "list", "--repo", "alianov/quantic-rag", "--workflow", "check-and-deploy.yml",
        "--commit", revision, "--event", "push", "--limit", "1", "--json", "status,conclusion,headSha,url",
    ], text=True))
    if not runs or runs[0]["headSha"] != revision or runs[0]["status"] != "completed" or runs[0]["conclusion"] != "success":
        raise SystemExit("Latest push CI for this exact commit must complete successfully before deployment")
    return runs[0]["url"]



def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--account", help="Optional operator Google account; defaults to the active CLI account")
    parser.add_argument("--edge", action="store_true", help="Start the optional Caddy HTTPS edge")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    config = json.loads((ROOT / "infra/gcp.json").read_text())
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if not re.fullmatch(r"[a-f0-9]{40}", revision):
        raise SystemExit("Cannot identify source commit")
    subprocess.run(["git", "diff", "--exit-code", "HEAD", "--"], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    prefix = ["gcloud", "compute"]
    common = ["--project=" + config["project_id"], "--zone=" + config["zone"], "--tunnel-through-iap", "--quiet"]
    if args.account:
        common.append("--account=" + args.account)
    release = config["deployment_directory"] + "/releases/" + revision
    if args.dry_run:
        print(json.dumps({"commit": revision, "project": config["project_id"], "vm": config["instance"],
                          "release": release, "edge": args.edge}, indent=2))
        return

    print("CI gate passed: " + require_ci(revision))

    def ssh(command, capture=False):
        result = subprocess.run(prefix + ["ssh", config["instance"], *common, "--command=set -eu; " + command],
                                text=True, capture_output=capture, check=True)
        return result.stdout.strip() if capture else None

    previous = ssh("test -L /opt/quantic-rag/current && readlink -f /opt/quantic-rag/current || true", capture=True)
    if previous and not re.fullmatch(r"/opt/quantic-rag/releases/[a-f0-9]{40}", previous):
        raise SystemExit("Unexpected previous release path")
    with tempfile.TemporaryDirectory(prefix="quantic-deploy-") as directory:
        archive = Path(directory) / "release.tar.gz"
        subprocess.run(["git", "archive", "--format=tar.gz", "--output=" + str(archive), revision], cwd=ROOT, check=True)
        remote_archive = "/tmp/quantic-rag-" + revision + ".tar.gz"
        subprocess.run(prefix + ["scp", str(archive), config["instance"] + ":" + remote_archive, *common], check=True)
        ssh("sudo install -d -m 0755 " + shlex.quote(release)
            + " && sudo tar --no-same-owner -xzf " + shlex.quote(remote_archive) + " -C " + shlex.quote(release)
            + " && rm -f " + shlex.quote(remote_archive))

    def compose(path, commit):
        return ("sudo env QUANTIC_SECRET_DIR=/etc/quantic-rag/secrets QUANTIC_APP_IMAGE=quantic-rag-app:" + commit
                + " docker compose --project-directory " + shlex.quote(path)
                + " --env-file /etc/quantic-rag/app.env")

    ssh("sudo install -d -m 0700 /etc/quantic-rag && "
        "if ! sudo test -f /etc/quantic-rag/app.env; then "
        "printf 'APP_ENV=production\\nPUBLIC_ORIGIN=https://rag-quantic.druim.io\\n' "
        "| sudo tee /etc/quantic-rag/app.env >/dev/null; sudo chmod 0600 /etc/quantic-rag/app.env; fi")
    ssh("sudo install -m 0755 " + shlex.quote(release + "/infra/metadata-firewall.sh")
        + " /usr/local/sbin/quantic-metadata-firewall && sudo install -m 0644 "
        + shlex.quote(release + "/infra/quantic-metadata-firewall.service")
        + " /etc/systemd/system/quantic-metadata-firewall.service"
        + " && sudo systemctl daemon-reload && sudo /usr/local/sbin/quantic-metadata-firewall"
        + " && sudo systemctl enable --now quantic-metadata-firewall.service"
        + " && sudo systemctl is-active --quiet quantic-metadata-firewall.service")
    dc = compose(release, revision)
    try:
        ssh(dc + " build app && " + dc + " run --rm --no-deps -T migrate && "
            + dc + " run --rm --no-deps -T ingest && " + dc + " up -d --no-deps --wait app")
        if args.edge:
            ssh(dc + " --profile edge up -d --no-deps edge")
    except subprocess.CalledProcessError:
        if previous:
            print("Deployment failed; restoring the previous app container.")
            ssh(compose(previous, previous.rsplit("/", 1)[1]) + " up -d --no-deps --wait app")
        raise
    ssh("sudo ln -sfn " + shlex.quote(release) + " /opt/quantic-rag/current")
    print("Deployed commit " + revision + ". DNS and Cloudflare Access must be configured before public sign-in.")


if __name__ == "__main__":
    main()
