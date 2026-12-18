#!/usr/bin/env python3
"""Restore test of one Barman Cloud backup of a CloudNativePG Cluster.

The CronJob `<cluster>-restore-test` runs this program once a month in the namespace of the
Cluster. The program recovers a scratch Cluster from the ObjectStore of the source (the template
`bootstrap.recovery` with `externalClusters[].plugin`), waits until the scratch Cluster is Ready,
runs one query for a known row in a check pod, and deletes the check pod, the scratch Cluster and its
claim. It exits 1 when any step fails, so the Job fails, and Kubernetes then keeps the last
successful time of the CronJob.

The scratch Cluster archives no WAL: the program refuses a template with a plugin that sets
`isWALArchiver: true`, and the scratch Cluster reads the ObjectStore through
`externalClusters[].plugin` only. So the test writes nothing to the ObjectStore of the source. The
program never changes the Cluster that it tests: it refuses a template with the name of the source,
and it only reads the image name of that Cluster, so that the scratch Cluster and the check pod run
the same PostgreSQL image (a recovery needs the major version of its backup). It calls no other
object than the scratch Cluster, the check pod and the list of claims.

Python standard library only. It calls the Kubernetes API with the token of its ServiceAccount.

Settings (environment variables):
  NAMESPACE        namespace of the source and of the scratch objects (required)
  SOURCE_CLUSTER   name of the Cluster under test, which the program never touches (required)
  TEMPLATE         JSON file with the scratch Cluster (required)
  CHECK_SQL        query that gives a number in its first column (required)
  CHECK_DATABASE   database that the query reads (required)
  CHECK_MIN        the smallest number that passes (default 1)
  POD_NAME, POD_UID  the pod that runs the program; it owns the scratch objects, so Kubernetes
                   deletes them with that pod if the cleanup below cannot run
  KUBERNETES_API   base URL (default https://$KUBERNETES_SERVICE_HOST:$KUBERNETES_SERVICE_PORT)
  TOKEN_FILE, CA_FILE  the ServiceAccount token and CA of the pod
  CLUSTER_TIMEOUT  seconds that the scratch Cluster has to become Ready (default 1800)
  CHECK_TIMEOUT    seconds that the check pod has to end (default 300)
  CLEANUP_TIMEOUT  seconds that each deletion has to finish (default 300)
  POLL_SECONDS     seconds between two reads of an object (default 10)
"""

from __future__ import annotations

import json
import os
import signal
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Mapping

_CLUSTER_GROUP = "/apis/postgresql.cnpg.io/v1"


class Failure(Exception):
    """A step of the restore test failed."""


def say(message: str) -> None:
    print(message, flush=True)


class Api:
    """The few calls that the program makes to the Kubernetes API."""

    def __init__(self, base: str, token: str | None, ca_file: str | None) -> None:
        self.base = base.rstrip("/")
        self.token = token
        self.context = ssl.create_default_context(cafile=ca_file) if base.startswith("https") else None

    def request(self, method: str, path: str, body: Any = None, text: bool = False) -> tuple[int, Any]:
        data = json.dumps(body).encode() if body is not None else None
        request = urllib.request.Request(self.base + path, data=data, method=method)
        request.add_header("Accept", "text/plain" if text else "application/json")
        if data is not None:
            request.add_header("Content-Type", "application/json")
        if self.token:
            request.add_header("Authorization", f"Bearer {self.token}")
        try:
            with urllib.request.urlopen(request, timeout=60, context=self.context) as response:
                payload = response.read().decode()
                return response.status, (payload if text else json.loads(payload or "{}"))
        except urllib.error.HTTPError as error:
            payload = error.read().decode()
            try:
                return error.code, json.loads(payload or "{}")
            except json.JSONDecodeError:
                return error.code, {"message": payload}
        except (urllib.error.URLError, OSError) as error:
            raise Failure(f"{method} {path}: {error}") from error


def _clusters(namespace: str) -> str:
    return f"{_CLUSTER_GROUP}/namespaces/{namespace}/clusters"


def _pods(namespace: str) -> str:
    return f"/api/v1/namespaces/{namespace}/pods"


def _claims(namespace: str) -> str:
    return f"/api/v1/namespaces/{namespace}/persistentvolumeclaims"


def _expect(code: int, body: Any, wanted: set[int], what: str) -> Any:
    if code not in wanted:
        raise Failure(f"{what}: the API answered {code}: {body.get('message') or body.get('reason') or body}")
    return body


def check_template(template: Mapping[str, Any], source: str) -> str:
    """Refuse a template that could write to the ObjectStore or touch the source. Returns its name."""
    if template.get("kind") != "Cluster":
        raise Failure("the template is no Cluster")
    name = template.get("metadata", {}).get("name", "")
    if not name or name == source:
        raise Failure(f"the template names the Cluster {name or '(none)'}, which is the Cluster under test ({source})")
    spec = template.get("spec", {})
    if "recovery" not in spec.get("bootstrap", {}):
        raise Failure("the template has no bootstrap.recovery")
    # `plugins` makes a WAL archiver of the scratch Cluster, and so does `plugin` of an external
    # Cluster that sets the same field.
    plugins = list(spec.get("plugins") or [])
    plugins += [c.get("plugin") or {} for c in spec.get("externalClusters") or []]
    archivers = [plugin.get("name") for plugin in plugins if plugin.get("isWALArchiver") is True]
    if archivers:
        raise Failure(f"the template sets isWALArchiver: true on the plugin {archivers}, which would archive WAL")
    say(f"assertion: scratch Cluster {name} sets no plugin with isWALArchiver: true")
    return name


def _wait(deadline: float, interval: float, step: Any) -> Any:
    """Call `step` until it gives a value that is not None, or until the deadline."""
    while True:
        value = step()
        if value is not None or time.monotonic() >= deadline:
            return value
        time.sleep(interval)


def _delete_and_wait(api: Api, path: str, what: str, timeout: float, interval: float) -> None:
    code, body = api.request("DELETE", path, {"propagationPolicy": "Foreground"})
    if code == 404:
        return
    _expect(code, body, {200, 202}, f"delete {what}")
    gone = _wait(
        time.monotonic() + timeout,
        interval,
        lambda: True if api.request("GET", path)[0] == 404 else None,
    )
    if not gone:
        raise Failure(f"{what} still exists {timeout:g} s after its deletion")


def _cluster_ready(cluster: Mapping[str, Any]) -> bool:
    status = cluster.get("status", {})
    for condition in status.get("conditions", []) or []:
        if condition.get("type") == "Ready":
            return condition.get("status") == "True"
    return False


def _check_pod(name: str, cluster: str, image: str, cfg: Mapping[str, Any]) -> dict[str, Any]:
    superuser = {"name": f"{cluster}-superuser"}

    def secret(key: str) -> dict[str, Any]:
        return {"secretKeyRef": {**superuser, "key": key}}

    script = (
        "set -eu\n"
        # kube-router admits a new pod into the policy of the database some seconds after its
        # start, and refuses its connections until then (#1593).
        "tries=0\n"
        "until pg_isready -q; do\n"
        "  tries=$((tries + 1))\n"
        # On the last try, psql runs and reports its error. 60 tries of at most 3 s and 59
        # sleeps end before activeDeadlineSeconds, which also covers the image pull.
        '  [ "$tries" -lt 60 ] || break\n'
        "  sleep 1\n"
        "done\n"
        'n=$(psql -v ON_ERROR_STOP=1 -tA -c "$CHECK_SQL")\n'
        'echo "known row query gave $n"\n'
        '[ "${n:-0}" -ge "$CHECK_MIN" ]\n'
    )
    return {
        "apiVersion": "v1",
        "kind": "Pod",
        "metadata": {
            "name": name,
            "namespace": cfg["namespace"],
            "labels": {
                "app.kubernetes.io/name": name,
                "app.kubernetes.io/component": "restore-test-check",
                "app.kubernetes.io/part-of": "devops-cli-stack",
            },
            "ownerReferences": [cfg["owner"]],
        },
        "spec": {
            "restartPolicy": "Never",
            "automountServiceAccountToken": False,
            "activeDeadlineSeconds": int(max(cfg["check_timeout"], 1)),
            "securityContext": {
                "runAsNonRoot": True,
                "runAsUser": 26,
                "runAsGroup": 26,
                "seccompProfile": {"type": "RuntimeDefault"},
            },
            "containers": [
                {
                    "name": "psql",
                    "image": image,
                    "imagePullPolicy": "IfNotPresent",
                    "command": ["sh", "-c", script],
                    "env": [
                        {"name": "PGHOST", "value": f"{cluster}-rw"},
                        {"name": "PGPORT", "value": "5432"},
                        {"name": "PGDATABASE", "value": cfg["database"]},
                        {"name": "PGSSLMODE", "value": "require"},
                        {"name": "PGCONNECT_TIMEOUT", "value": "10"},
                        {"name": "PGUSER", "valueFrom": secret("username")},
                        {"name": "PGPASSWORD", "valueFrom": secret("password")},
                        {"name": "CHECK_SQL", "value": cfg["sql"]},
                        {"name": "CHECK_MIN", "value": str(cfg["minimum"])},
                    ],
                    "securityContext": {
                        "allowPrivilegeEscalation": False,
                        "readOnlyRootFilesystem": True,
                        "capabilities": {"drop": ["ALL"]},
                    },
                    "resources": {
                        "requests": {"cpu": "10m", "memory": "32Mi"},
                        "limits": {"memory": "128Mi"},
                    },
                }
            ],
        },
    }


def _config(env: Mapping[str, str]) -> dict[str, Any]:
    missing = [
        key
        for key in ("NAMESPACE", "SOURCE_CLUSTER", "TEMPLATE", "CHECK_SQL", "CHECK_DATABASE")
        if not env.get(key)
    ]
    if missing:
        raise Failure("missing settings: " + ", ".join(missing))
    owner = {}
    if env.get("POD_NAME") and env.get("POD_UID"):
        owner = {"apiVersion": "v1", "kind": "Pod", "name": env["POD_NAME"], "uid": env["POD_UID"]}
    return {
        "namespace": env["NAMESPACE"],
        "source": env["SOURCE_CLUSTER"],
        "template": env["TEMPLATE"],
        "sql": env["CHECK_SQL"],
        "database": env["CHECK_DATABASE"],
        "minimum": int(env.get("CHECK_MIN", "1")),
        "owner": owner,
        "cluster_timeout": float(env.get("CLUSTER_TIMEOUT", "1800")),
        "check_timeout": float(env.get("CHECK_TIMEOUT", "300")),
        "cleanup_timeout": float(env.get("CLEANUP_TIMEOUT", "300")),
        "interval": float(env.get("POLL_SECONDS", "10")),
    }


def _cleanup(api: Api, cfg: Mapping[str, Any], cluster: str, pod: str) -> list[str]:
    """Delete the check pod and the scratch Cluster, and check that no claim stays."""
    namespace, timeout, interval = cfg["namespace"], cfg["cleanup_timeout"], cfg["interval"]
    problems: list[str] = []
    for what, path in (
        (f"check pod {pod}", f"{_pods(namespace)}/{pod}"),
        (f"scratch Cluster {cluster}", f"{_clusters(namespace)}/{cluster}"),
    ):
        try:
            _delete_and_wait(api, path, what, timeout, interval)
            say(f"deleted {what}")
        except Failure as error:
            problems.append(str(error))
    selector = urllib.parse.quote(f"cnpg.io/cluster={cluster}")
    claims_path = f"{_claims(namespace)}?labelSelector={selector}"

    def no_claim() -> list[str] | None:
        code, body = api.request("GET", claims_path)
        if code != 200:
            return [f"the claim list answered {code}"]
        names = [item["metadata"]["name"] for item in body.get("items", [])]
        return None if names else []

    try:
        left = _wait(time.monotonic() + timeout, interval, no_claim)
        if left is None:
            code, body = api.request("GET", claims_path)
            names = [item["metadata"]["name"] for item in body.get("items", [])]
            problems.append(f"claim of the scratch Cluster stays {timeout:g} s after its deletion: {names}")
        else:
            say("no claim of the scratch Cluster stays")
    except Failure as error:
        problems.append(str(error))
    return problems


def run(env: Mapping[str, str]) -> None:
    cfg = _config(env)
    namespace, interval = cfg["namespace"], cfg["interval"]
    try:
        template = json.loads(Path(cfg["template"]).read_text())
    except (OSError, json.JSONDecodeError) as error:
        raise Failure(f"cannot read the template {cfg['template']}: {error}") from error
    cluster = check_template(template, cfg["source"])
    pod = f"{cluster}-check"

    token_file = Path(env.get("TOKEN_FILE", "/var/run/secrets/kubernetes.io/serviceaccount/token"))
    token = token_file.read_text().strip() if token_file.is_file() else None
    host, port = env.get("KUBERNETES_SERVICE_HOST", ""), env.get("KUBERNETES_SERVICE_PORT", "443")
    base = env.get("KUBERNETES_API") or f"https://{host}:{port}"
    api = Api(base, token, env.get("CA_FILE", "/var/run/secrets/kubernetes.io/serviceaccount/ca.crt"))

    say(f"restore test of the backups of {cfg['source']} in namespace {namespace}")
    code, source = api.request("GET", f"{_clusters(namespace)}/{cfg['source']}")
    _expect(code, source, {200}, f"read the Cluster {cfg['source']}")
    image = source.get("spec", {}).get("imageName")
    if not image:
        raise Failure(f"the Cluster {cfg['source']} sets no imageName")
    say(f"PostgreSQL image of the source: {image}")
    for what, path in (("check pod", f"{_pods(namespace)}/{pod}"), ("scratch Cluster", f"{_clusters(namespace)}/{cluster}")):
        if api.request("GET", path)[0] == 200:
            say(f"deleting the leftover {what} of an earlier run")
            _delete_and_wait(api, path, f"leftover {what}", cfg["cleanup_timeout"], interval)

    body = json.loads(json.dumps(template))
    body["spec"]["imageName"] = image
    body["metadata"]["namespace"] = namespace
    if cfg["owner"]:
        body["metadata"]["ownerReferences"] = [cfg["owner"]]
    code, answer = api.request("POST", _clusters(namespace), body)
    _expect(code, answer, {200, 201}, f"create the scratch Cluster {cluster}")
    say(f"created the scratch Cluster {cluster}")

    started = time.monotonic()
    error: BaseException | None = None
    try:
        def ready() -> bool | None:
            code, current = api.request("GET", f"{_clusters(namespace)}/{cluster}")
            if code == 200 and _cluster_ready(current):
                return True
            return None

        if not _wait(started + cfg["cluster_timeout"], interval, ready):
            raise Failure(f"the scratch Cluster {cluster} is not Ready after {cfg['cluster_timeout']:g} s")
        say(f"the scratch Cluster {cluster} is Ready after {time.monotonic() - started:.0f} s")

        pod_body = _check_pod(pod, cluster, image, cfg)
        code, answer = api.request("POST", _pods(namespace), pod_body)
        _expect(code, answer, {200, 201}, f"create the check pod {pod}")

        def ended() -> str | None:
            code, current = api.request("GET", f"{_pods(namespace)}/{pod}")
            phase = current.get("status", {}).get("phase") if code == 200 else None
            return phase if phase in {"Succeeded", "Failed"} else None

        phase = _wait(time.monotonic() + cfg["check_timeout"], interval, ended)
        code, log = api.request("GET", f"{_pods(namespace)}/{pod}/log", text=True)
        if code == 200:
            say(f"log of the check pod:\n{log.rstrip()}")
        if phase is None:
            raise Failure(f"the check pod {pod} did not end in {cfg['check_timeout']:g} s")
        if phase != "Succeeded":
            raise Failure(f"the check pod {pod} ended {phase}: the known row is absent or unreadable")
    except BaseException as caught:  # the cleanup runs for a signal too
        error = caught
        raise
    finally:
        problems = _cleanup(api, cfg, cluster, pod)
        if problems and error is None:
            raise Failure("\n".join(problems))
        for problem in problems:
            print(f"cleanup problem: {problem}", file=sys.stderr, flush=True)
    say(f"restore test passed: the scratch Cluster {cluster} held the known row, and no scratch object stays")


def main(argv: list[str] | None = None, environ: Mapping[str, str] | None = None) -> int:
    env = os.environ if environ is None else environ
    try:
        run(env)
    except (Failure, OSError, ValueError, KeyError) as error:
        print(f"restore test FAILED:\n{error}", file=sys.stderr, flush=True)
        return 1
    return 0


def _terminate(signum: int, _frame: Any) -> None:
    raise SystemExit(128 + signum)


if __name__ == "__main__":
    signal.signal(signal.SIGTERM, _terminate)
    sys.exit(main())
