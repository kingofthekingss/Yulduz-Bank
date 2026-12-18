# Contributing to Yulduz Bank

Start with the [setup instructions](README.md#quick-start) and the [architecture guide](docs/architecture.md). Use a separate branch and a fresh demo database.

## Before opening a pull request

- Explain the problem, the change and the trade-off. For a new design pattern, identify its collaborators and why a simpler approach would be harder to maintain.
- Add a focused test for changed behavior. For transfers, check both balances, both histories and a rejected transfer. For staff actions, check role restrictions and duplicate submissions.
- Run [pytest](README.md#tests). For UI changes, check customer and staff views separately and use fictional data in screenshots.
- Update affected diagrams and setup commands. Keep documentation in English and preserve third-party notices.
- Review `git diff --cached --stat` and `git diff --cached --check`. Stage only intended files. Exclude local databases, environment files, session data, virtual environments and private course materials.

Open a pull request against `main` with a summary, verification steps and known limitations. Review the Windows, Linux and macOS checks in [Actions](https://github.com/kingofthekingss/Yulduz-Bank/actions).

For suspected security problems, follow [SECURITY.md](SECURITY.md) before sharing details.
