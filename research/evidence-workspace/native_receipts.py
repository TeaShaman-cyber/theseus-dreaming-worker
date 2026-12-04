"""Research-only native bundle observations, not scientific validation."""
import hashlib
import json
import re

from dependent import digest

VERSION = "native-bundle-v1"
HEX40 = re.compile(r"[0-9a-f]{40}")
HEX64 = re.compile(r"[0-9a-f]{64}")
MEMBER = re.compile(r"[A-Za-z0-9._-]+")
TYPES = {"str": str, "list": list, "bool": bool, "int": int, "float": float}


def sha(data):
    return hashlib.sha256(data).hexdigest()


def strict_object(pairs):
    out = {}
    for key, value in pairs:
        if key in out:
            raise ValueError("duplicate JSON key")
        out[key] = value
    return out


def reject_constant(_):
    raise ValueError("nonfinite JSON constant")


def scope_valid(scope):
    if type(scope) is not dict or set(scope) != {
        "repository", "directory", "case", "role", "schema", "members", "shape"
    }:
        return False
    if not all(type(scope[k]) is str and 0 < len(scope[k]) <= 256
               for k in ("repository", "directory", "case", "role", "schema")):
        return False
    members = scope["members"]
    shape = scope["shape"]
    return (type(members) is list and 1 <= len(members) <= 16
            and all(type(m) is str and MEMBER.fullmatch(m) and m not in (".", "..", "SHA256SUMS")
                    for m in members)
            and len(set(members)) == len(members) and "result.json" in members
            and type(shape) is dict and shape.get("case") == "str"
            and all(type(k) is str and type(v) is str and v in TYPES for k, v in shape.items()))


def manifest_members(raw):
    if type(raw) is not bytes or not 1 <= len(raw) <= 8192:
        raise ValueError("manifest bounds")
    out = {}
    for line in raw.decode("ascii").splitlines():
        h, name = line.split("  ")
        if not HEX64.fullmatch(h) or not MEMBER.fullmatch(name) or name in out:
            raise ValueError("manifest member")
        out[name] = h
    return out


def identity(receipt):
    return digest({k: receipt[k] for k in ("adapter", "scope", "manifest_sha256", "members")})


def project_bundle(scope, revision, manifest, files, coverage):
    """Callers supply the bounded, provenance-checked bytes; no I/O here."""
    if not scope_valid(scope) or type(revision) is not str or not HEX40.fullmatch(revision):
        raise ValueError("invalid scope or revision")
    if coverage not in ("COMPLETE", "PARTIAL", "STALE"):
        raise ValueError("invalid coverage")
    result = dict(adapter=VERSION, scope=json.loads(json.dumps(scope)), revision=revision,
                  coverage=coverage, status="UNRESOLVED")
    if coverage != "COMPLETE":
        return dict(result, reason="coverage")
    try:
        roster = manifest_members(manifest)
        if set(roster) != set(scope["members"]) or set(files) != set(roster):
            raise ValueError("member roster")
        if any(type(files[name]) is not bytes or len(files[name]) > 1_000_000
               or sha(files[name]) != expected for name, expected in roster.items()):
            raise ValueError("member identity")
        obj = json.loads(files["result.json"], object_pairs_hook=strict_object,
                         parse_constant=reject_constant)
        if (type(obj) is not dict or set(obj) != set(scope["shape"])
                or obj.get("case") != scope["case"]
                or any(type(obj[k]) is not TYPES[v] for k, v in scope["shape"].items())):
            raise ValueError("result shape")
    except (ValueError, TypeError, UnicodeError, KeyError) as exc:
        return dict(result, reason=str(exc))
    result.update(status="OBSERVED", manifest_sha256=sha(manifest), members=roster)
    return dict(result, fingerprint=identity(result))


def valid(receipt):
    if type(receipt) is not dict or set(receipt) != {
        "adapter", "scope", "revision", "coverage", "status", "manifest_sha256",
        "members", "fingerprint"
    }:
        return False
    scope = receipt["scope"]
    members = receipt["members"]
    return (receipt["adapter"] == VERSION and scope_valid(scope)
            and receipt["status"] == "OBSERVED" and receipt["coverage"] == "COMPLETE"
            and type(receipt["revision"]) is str and HEX40.fullmatch(receipt["revision"])
            and type(receipt["manifest_sha256"]) is str and HEX64.fullmatch(receipt["manifest_sha256"])
            and type(members) is dict and set(members) == set(scope["members"])
            and all(type(h) is str and HEX64.fullmatch(h) for h in members.values())
            and receipt["fingerprint"] == identity(receipt))


def compare(prior, incoming):
    decision = "UNRESOLVED"
    if valid(prior) and valid(incoming) and prior["scope"] == incoming["scope"]:
        decision = "SAME_BOUND_CONTENT" if prior["fingerprint"] == incoming["fingerprint"] else "REVIEW"
    return dict(decision=decision, prior=prior, incoming=incoming,
                support_status="NOT_ASSESSED")


def bound_revision(receipt):
    return (type(receipt) is dict and scope_valid(receipt.get("scope"))
            and type(receipt.get("revision")) is str and HEX40.fullmatch(receipt["revision"]))


def lifecycle(prior, incoming, event):
    """Only a bound new merge observation, never infer earlier open status."""
    result = dict(decision="UNRESOLVED", prior_status="UNKNOWN", event=event)
    if (bound_revision(prior) and bound_revision(incoming)
            and prior["scope"] == incoming["scope"]
            and type(event) is dict
            and set(event) == {"repository", "number", "head", "merge", "merged"}
            and event["repository"] == prior["scope"]["repository"]
            and type(event["number"]) is int and event["number"] > 0
            and event["merged"] is True and event["head"] == prior["revision"]
            and event["merge"] == incoming["revision"] and event["head"] != event["merge"]):
        result.update(decision="REVIEW", relation="NEW_MERGE_OBSERVATION")
    return result


def prepare(prior, incoming, event):
    return dict(content=compare(prior, incoming), lifecycle=lifecycle(prior, incoming, event),
                independent_discovery="REQUIRED_SEPARATELY")
