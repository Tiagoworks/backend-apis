#!/usr/bin/env python3
"""Checagem deterministica de higiene para projetos backend e APIs (stdlib).

Varre um diretorio (ignorando node_modules, .git, dist, .venv, __pycache__)
verificando: segredos hardcoded, .env no .gitignore quando .env/.env.example
existir, CORS '*' com credentials: true, concatenacao/interpolacao suspeita
em SQL (sem falso positivo em tagged templates seguros como sql`...`),
Dockerfile com tag :latest e presenca de rota de healthcheck.
Retorna exit code 0 (PASS), 1 (FAIL) ou 2 (diretorio invalido).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

IGNORE_DIRS = {"node_modules", ".git", "dist", ".venv", "venv", "__pycache__", "build", ".next", "coverage"}
TEXT_EXTS = {
    ".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".py", ".go", ".java",
    ".cs", ".php", ".rb", ".rs", ".sql", ".yml", ".yaml", ".json", ".toml",
    ".env", ".txt",
}
SKIP_NAMES = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml", ".env.example", ".env.sample"}

SECRET_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("aws_key", re.compile(r"(?:AKIA|ASIA)[0-9A-Z]{16}")),
    ("github_tok", re.compile(r"(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,})")),
    ("google_key", re.compile(r"AIza[0-9A-Za-z\-_]{35}")),
    ("ai_key", re.compile(r"sk-(?:proj-|ant-[A-Za-z0-9_-]+-)?[A-Za-z0-9_-]{20,}")),
    ("stripe_key", re.compile(r"(?:sk|rk)_live_[0-9A-Za-z]{16,}")),
    ("priv_key_hdr", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----")),
    ("hardcoded_assign", re.compile(r'''(?i)\b(?:api_?key|secret_?key|access_?token|auth_?token|client_?secret|db_?password|database_?password)\b\s*[:=]\s*['"]([^'"\s]{12,})['"]''')),
]
PLACEHOLDER_HINTS = ("your_", "seu_", "example", "sample", "placeholder", "changeme", "dummy", "fake", "xxx", "<", "${", "{{")

SQL_INTERP_PATTERNS = [
    re.compile(r'''f["']\s*(?:SELECT|INSERT|UPDATE|DELETE)\b[^"']*\{''', re.IGNORECASE),
    # Ignora tagged templates parametrizados seguros (ex.: Drizzle sql`...`, Prisma.sql`...`)
    re.compile(r'''(?<![A-Za-z0-9_$.])`\s*(?:SELECT|INSERT|UPDATE|DELETE)\b[^`]*\$\{''', re.IGNORECASE),
    re.compile(r'''["']\s*(?:SELECT\b[^"']*\bFROM\b|INSERT\b\s+INTO\b|UPDATE\b[^"']*\bSET\b|DELETE\b\s+FROM\b)[^"']*["']\s*\+''', re.IGNORECASE),
]
HEALTH_RE = re.compile(r'''["'`](?:/api)?/(?:healthz?|readyz)(?:/(?:live|ready))?["'`]''')
DOCKER_LATEST_RE = re.compile(r"^\s*FROM\s+\S+:latest(?:\s|$)", re.IGNORECASE | re.MULTILINE)


def is_placeholder(text: str) -> bool:
    low = text.lower()
    return any(h in low for h in PLACEHOLDER_HINTS)


def check_cors_wildcard_credentials(content: str) -> bool:
    has_wildcard = bool(
        re.search(r'''origin\s*[:=]\s*['"]\*['"]|allow_origins\s*=\s*\[\s*['"]\*['"]\s*\]|Access-Control-Allow-Origin['"]?\s*[:,]\s*['"]\*['"]''', content, re.IGNORECASE)
    )
    has_creds = bool(
        re.search(r'''(?:credentials|allow_credentials|supports_credentials)\s*[:=]\s*(?:true|True)|Access-Control-Allow-Credentials['"]?\s*[:,]\s*['"]true['"]''', content)
    )
    return has_wildcard and has_creds


def scan_directory(root: Path) -> dict[str, Any]:
    findings: list[dict[str, Any]] = []
    scanned_files = 0
    has_env_marker = False
    has_health_route = False

    gitignore_path = root / ".gitignore"
    gitignore_text = gitignore_path.read_text(encoding="utf-8", errors="replace") if gitignore_path.is_file() else ""

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in IGNORE_DIRS)
        for fname in sorted(filenames):
            fpath = Path(dirpath) / fname
            rel = str(fpath.relative_to(root))

            if fname in {".env", ".env.example", ".env.local"}:
                has_env_marker = True

            is_dockerfile = fname == "Dockerfile" or fname.startswith("Dockerfile.")
            if fname in SKIP_NAMES:
                continue
            if not is_dockerfile and fpath.suffix.lower() not in TEXT_EXTS:
                continue
            try:
                if fpath.stat().st_size > 1_000_000:
                    continue
                content = fpath.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            scanned_files += 1

            if not fname.startswith(".env"):
                for label, pat in SECRET_PATTERNS:
                    sm = pat.search(content)
                    if sm and not is_placeholder(sm.group(0)):
                        findings.append(
                            {
                                "code": f"SECRET_{label.upper()}",
                                "severity": "FAIL",
                                "file": rel,
                                "message": f"Possivel segredo hardcoded ({label}).",
                            }
                        )

            if check_cors_wildcard_credentials(content):
                findings.append(
                    {
                        "code": "CORS_WILDCARD_CREDENTIALS",
                        "severity": "FAIL",
                        "file": rel,
                        "message": "CORS com '*' combinado com credentials=true.",
                    }
                )

            for pat in SQL_INTERP_PATTERNS:
                if pat.search(content):
                    findings.append(
                        {
                            "code": "SQL_INTERPOLATION",
                            "severity": "FAIL",
                            "file": rel,
                            "message": "Concatenacao ou interpolacao suspeita em query SQL.",
                        }
                    )
                    break

            if is_dockerfile and DOCKER_LATEST_RE.search(content):
                findings.append(
                    {
                        "code": "DOCKER_LATEST_TAG",
                        "severity": "FAIL",
                        "file": rel,
                        "message": "Dockerfile usa tag mutavel ':latest'.",
                    }
                )

            if HEALTH_RE.search(content):
                has_health_route = True

    if has_env_marker:
        has_env_ignored = bool(re.search(r"^\s*\.env(?:\*|\.\*|\s|$)", gitignore_text, re.MULTILINE))
        has_env_local_ignored = bool(re.search(r"^\s*\.env\.local(?:\s|$)", gitignore_text, re.MULTILINE))
        env_file_exists = (root / ".env").is_file()
        if not (has_env_ignored or (not env_file_exists and has_env_local_ignored)):
            findings.append(
                {
                    "code": "ENV_NOT_GITIGNORED",
                    "severity": "FAIL",
                    "file": ".gitignore",
                    "message": ".env ou .env.example existe, mas '.env' nao esta protegido no .gitignore.",
                }
            )

    if not has_health_route:
        findings.append(
            {
                "code": "MISSING_HEALTHCHECK",
                "severity": "FAIL",
                "file": "*",
                "message": "Nenhuma rota de healthcheck (/health, /healthz ou /readyz) encontrada.",
            }
        )

    fail_count = sum(1 for f in findings if f["severity"] == "FAIL")
    return {
        "status": "FAIL" if fail_count > 0 else "PASS",
        "root": str(root),
        "scanned_files": scanned_files,
        "has_health_route": has_health_route,
        "has_env_marker": has_env_marker,
        "fail_count": fail_count,
        "findings": findings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Auditoria deterministica de higiene para projetos backend e APIs."
    )
    parser.add_argument("directory", nargs="?", default=".", help="Diretorio raiz do projeto backend.")
    parser.add_argument("--json", action="store_true", help="Emite saida em JSON estruturado.")
    args = parser.parse_args()

    root = Path(args.directory).resolve()
    if not root.is_dir():
        msg = f"Diretorio invalido ou inexistente: '{args.directory}'"
        if args.json:
            print(json.dumps({"status": "ERROR", "error": msg}, ensure_ascii=False, indent=2))
        else:
            print(f"ERRO: {msg}", file=sys.stderr)
        return 2

    result = scan_directory(root)
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(
            f"api_hygiene_check: {result['status']} | arquivos={result['scanned_files']} "
            f"| health={result['has_health_route']} | fails={result['fail_count']}"
        )
        for f in result["findings"]:
            print(f"  [{f['severity']}] {f['code']} ({f['file']}): {f['message']}")
        if not result["findings"]:
            print("  Higiene backend aprovada.")

    return 1 if result["status"] == "FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
