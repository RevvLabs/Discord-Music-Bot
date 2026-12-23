# Contributing

Thanks for helping out. Please follow the [Code of Conduct](CODE_OF_CONDUCT.md).

## Before you start

- **Bugs and features:** open an issue using one of the templates. For larger changes, open the issue before writing code.
- **Security problems:** do **not** open an issue. See the [Security Policy](SECURITY.md).

## Development setup

Follow the [Quick Start](README.md#-quick-start): Python 3.12+, PostgreSQL and a Lavalink v4 server. Use a separate test bot and database, never a production one. See [bots/README.md](bots/README.md) for the bot configuration.

## Making a change

1. Fork the repository and branch from `main`.
2. Keep each pull request to one fix or feature.
3. Follow the style of the surrounding code. Commands go in `cogs/commands/`, their embeds in `utils/embed_designs/`, and table schemas in `database/`.
4. There is no automated test suite, so run the bot and try your change in a test server.
5. Use [Conventional Commits](https://www.conventionalcommits.org/) messages, such as `fix: keep image cards in the channel`.
6. Open a pull request against `main` and fill in the template.

Never commit `.env`, `application.yml`, tokens or other credentials.

By contributing, you agree that your contributions are licensed under the [MIT License](LICENSE).
