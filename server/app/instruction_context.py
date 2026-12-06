"""Local AI-OS context admission; no direct transport, prompt injection or execution.

The trusted owner-side adapter must supply the approved manifest digest and
immutable snapshot bytes after independently authorizing acquisition. This
component is not an HTTP input boundary or an authorization decision.
"""
import hashlib
import hmac
import json
import re
from dataclasses import dataclass, field

ROOT_RECORDS = (
    "Directive.md",
    "Operational Roles.md",
    "Directory Mapping.md",
    "Memory.md",
    "Repositories.md",
    "apps-and-services.md",
)
DISCOVERY_RECORDS = (
    "AI-OS/CORE/MASTER_INDEX.md",
    "AI-OS/CORE/AGENTS.md",
)
RECORDS = ROOT_RECORDS + DISCOVERY_RECORDS
MAX_MANIFEST = 8192
MAX_RECORD = 512 * 1024
MAX_TOTAL = 2 * 1024 * 1024
_HEX = re.compile(r"[0-9a-f]{64}\Z")


class ContextRefused(ValueError):
    """No private paths, text, hashes or parser diagnostics in errors."""


def _refused():
    return ContextRefused("AI-OS context admission refused")


def _unique_pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise _refused()
        result[key] = value
    return result


def _digest(value):
    return hashlib.sha256(value).hexdigest()


@dataclass(frozen=True, slots=True)
class LocalRecord:
    name: str
    authority: str
    content: str = field(repr=False)


@dataclass(frozen=True, slots=True)
class LocalContext:
    records: tuple[LocalRecord, ...] = field(repr=False)

    def summary(self):
        """Aggregate only; never serialize the context object as an API response."""
        return {
            "state": "verified-local-snapshot",
            "root_records": len(ROOT_RECORDS),
            "discovery_records": len(DISCOVERY_RECORDS),
            "records_verified": len(self.records),
            "permissions_granted": False,
            "provider_transmission_authorized": False,
            "repository_instruction_review_complete": False,
        }


def _manifest_files(manifest_bytes, approved_manifest_sha256):
    try:
        if (type(manifest_bytes) is not bytes or not 1 <= len(manifest_bytes) <= MAX_MANIFEST
                or type(approved_manifest_sha256) is not str
                or not _HEX.fullmatch(approved_manifest_sha256)
                or not hmac.compare_digest(_digest(manifest_bytes), approved_manifest_sha256)):
            raise _refused()
        manifest = json.loads(manifest_bytes.decode("utf-8"), object_pairs_hook=_unique_pairs)
        if (type(manifest) is not dict or set(manifest) != {"schema_version", "files"}
                or type(manifest["schema_version"]) is not int or manifest["schema_version"] != 1):
            raise _refused()
        files = manifest["files"]
        if (type(files) is not dict or len(files) != len(RECORDS) or set(files) != set(RECORDS)
                or any(type(v) is not str or not _HEX.fullmatch(v) for v in files.values())):
            raise _refused()
        return files
    except (ValueError, TypeError, KeyError, RecursionError):
        raise _refused() from None


def acquire_local_context(manifest_bytes, approved_manifest_sha256, *, approved=False, read_record=None):
    """Owner-side acquisition contract, not a live transport or permission grant.

    A trusted, independently authorized reader must enforce the supplied byte
    limit before allocation and its own timeout, cancellation and scope.
    The caller must not expose this function or its reader to request inputs.
    Refuse before any read on absent approval or malformed manifest. Stop on
    the first refusal; no retry, partial context, or previous-success cache.
    """
    if approved is not True or not callable(read_record):
        raise _refused()
    files = _manifest_files(manifest_bytes, approved_manifest_sha256)
    snapshot = {}
    remaining = MAX_TOTAL
    try:
        for name in RECORDS:
            limit = min(MAX_RECORD, remaining)
            if limit < 1:
                raise _refused()
            raw = read_record(name, limit)
            if (type(raw) is not bytes or not 1 <= len(raw) <= limit
                    or not hmac.compare_digest(_digest(raw), files[name])):
                raise _refused()
            content = raw.decode("utf-8")
            if not content.strip() or "\x00" in content:
                raise _refused()
            snapshot[name] = raw
            remaining -= len(raw)
        return admit_local_context(snapshot, manifest_bytes, approved_manifest_sha256)
    except Exception:
        # Reader exceptions may contain private paths, credentials or text.
        raise _refused() from None


def admit_local_context(snapshot, manifest_bytes, approved_manifest_sha256):
    """Validate exact fixed-scope bytes, then provide ordered local references.

    No filesystem or network access. The pin is an independent owner approval,
    not a digest supplied by an API caller or derived from observed drift.
    Authority labels describe document ownership, not new permissions.
    A root/discovery snapshot does not complete task-specific or repo review.
    """
    try:
        files = _manifest_files(manifest_bytes, approved_manifest_sha256)
        if (type(snapshot) is not dict or len(snapshot) != len(RECORDS)
                or any(type(key) is not str for key in snapshot)
                or set(snapshot) != set(RECORDS)):
            raise _refused()
        # Copy the mapping before validation; values must be immutable bytes.
        values = tuple(snapshot[name] for name in RECORDS)
        if any(type(raw) is not bytes or not 1 <= len(raw) <= MAX_RECORD for raw in values):
            raise _refused()
        if sum(map(len, values)) > MAX_TOTAL:
            raise _refused()
        records = []
        for name, raw in zip(RECORDS, values, strict=True):
            expected = files[name]
            if (type(expected) is not str or not _HEX.fullmatch(expected)
                    or not hmac.compare_digest(_digest(raw), expected)):
                raise _refused()
            content = raw.decode("utf-8")
            if not content.strip() or "\x00" in content:
                raise _refused()
            authority = ("root-directive" if name == ROOT_RECORDS[0]
                         else "scoped-roles-reference" if name == ROOT_RECORDS[1]
                         else "root-reference" if name in ROOT_RECORDS
                         else "discovery-reference")
            records.append(LocalRecord(name, authority, content))
        return LocalContext(tuple(records))
    except (ValueError, TypeError, KeyError, UnicodeError, RecursionError):
        raise _refused() from None
