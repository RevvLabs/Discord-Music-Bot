# Security Policy

## Supported versions

Only the latest code on `main` receives security fixes.

## Reporting a vulnerability

**Please do not open a public issue, pull request or discussion for security problems.**

Report privately through GitHub: [**Report a vulnerability**](https://github.com/RevvLabs/Discord-Music-Bot/security/advisories/new).

Please include:

- What the problem is and what an attacker could do with it
- Steps to reproduce
- The affected file, command or configuration
- A suggested fix, if you have one

Remove tokens, passwords and database URLs from anything you attach. We will acknowledge your report, keep you updated while we work on a fix, and credit you if you wish.

## If you run this bot

- Never commit `.env` or `application.yml`.
- `BOT_OWNER_IDS` grants owner commands and jishaku, which can execute code on the host. List only people you fully trust.
- If a token or password leaks, reset it immediately.
