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
                + " QUANTIC_POSTGRES_IMAGE=quantic-rag-postgres:" + commit
                + " docker compose --project-directory " + shlex.quote(path)
                + " --env-file /etc/quantic-rag/.env")

    ssh("sudo test -f /etc/quantic-rag/.env || "
        "{ echo 'Create /etc/quantic-rag/.env from .env.production.example with real deployment values' >&2; exit 1; }")
    ssh("sudo install -m 0755 " + shlex.quote(release + "/infra/metadata-firewall.sh")
        + " /usr/local/sbin/quantic-metadata-firewall && sudo install -m 0644 "
        + shlex.quote(release + "/infra/quantic-metadata-firewall.service")
        + " /etc/systemd/system/quantic-metadata-firewall.service"
        + " && sudo systemctl daemon-reload && sudo /usr/local/sbin/quantic-metadata-firewall"
        + " && sudo systemctl enable --now quantic-metadata-firewall.service"
        + " && sudo systemctl is-active --quiet quantic-metadata-firewall.service")
    dc = compose(release, revision)
    if args.edge:
        ssh(dc + " --profile edge pull edge")
    ssh(dc + " build --pull --no-cache postgres app")
    ssh("sudo docker run --rm -v /var/run/docker.sock:/var/run/docker.sock "
        + "-v quantic-rag_trivy_cache:/root/.cache/ "
        + "aquasec/trivy:0.76.2@sha256:8f6bb947dbc528902e11f2f5be52f7b519f6a39d5d148f41166f2040499768fb "
        + "image --image-src docker --scanners vuln --severity CRITICAL --exit-code 1 quantic-rag-postgres:" + revision)
    # A corpus replacement must not serve an old app against partially replaced policies.
    ssh(dc + " stop app")
    try:
        ssh(dc + " up -d --no-deps --wait postgres && "
            + dc + " run --rm --no-deps -T database_bootstrap && "
            + dc + " run --rm --no-deps -T migrate && "
            + dc + " run --rm --no-deps -T ingest && " + dc + " up -d --no-deps --wait app")
        if args.edge:
            ssh(dc + " --profile edge up -d --no-deps edge")
    except subprocess.CalledProcessError:
        print("Deployment failed; app remains stopped. Restore and re-ingest a matching corpus before restarting.")
        raise
    ssh("sudo ln -sfn " + shlex.quote(release) + " /opt/quantic-rag/current")
    print("Deployed commit " + revision + ". DNS and Cloudflare Access must be configured before public sign-in.")


if __name__ == "__main__":
    main()
