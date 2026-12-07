# Security Policy

## Reporting a Vulnerability

If you discover a security issue in **PocketJarvis** (for example, a bypass in `run_safe_command`, secret-file exposure in `read_file_snippet`, or an OAuth token handling issue), please **do not** open a public issue.

Instead, report it privately via [GitHub Security Advisories](https://github.com/monchorox/pocket-jarvis/security/advisories/new) or email **soporte@monchox.dev** with reproduction steps.

## Built-in Safety Guarantees

- `.env` and `data/` (OAuth credentials, tokens, local memory) are gitignored by default.
- `read_file_snippet` blocks `.env`, key files, and credential files from being read aloud.
- `gmail_create_draft` only creates drafts and never sends emails automatically.
- `run_safe_command` blocks destructive patterns, disables command chaining on read-only auto-approval, and requires explicit `[s/N]` terminal confirmation for any non-read-only command.
