# Security policy

Yulduz Bank is an educational simulator for local demonstrations. It has no production banking integration. The team reviews reports against the current `main` branch. Older snapshots have no separate maintenance schedule.

## Report a concern

1. Use [Report a vulnerability](https://github.com/kingofthekingss/Yulduz-Bank/security/advisories/new) to send a private report to the maintainers.
2. If the form is unavailable, contact the project team privately through the course channel. If you have no direct contact, [open a public issue](https://github.com/kingofthekingss/Yulduz-Bank/issues/new) asking only for a private contact method. Leave out all technical details.
3. In private, include the commit, OS, Python version, affected feature, expected and observed behavior, and potential impact. Use fictional examples. Wait for a maintainer response before sharing details publicly.

Never attach a database, a session cookie, a password, a backup code, an authenticator QR code or an unredacted log. Use public issues only for non-sensitive problems.

## Safe classroom setup

- Start with `python serve.py --local` inside the virtual environment. Create the first Super Admin on a computer you control. Give each staff member a separate login and only the role needed.
- For a phone demonstration, use a trusted private network. LAN mode uses unencrypted HTTP and WebSocket traffic. Anyone who can reach the join page can create a guest profile. Stop the server after the demo.
- Keep staff access on the host computer. Avoid public tunnels, reverse proxies and port forwarding. This application makes access decisions using local connection information.
- Use fictitious data and unique demo passwords. Customer MFA is optional. Passwords use Argon2, but the SQLite file contains unencrypted TOTP secrets, profile history and session data. Protect the database and any copies.
- Keep the database outside shared directories. A custom `YULDUZ_DB` path may fall outside the default ignore rules. Check staged files before publishing.
- If data was shared accidentally, stop the demo, notify the team privately and replace affected credentials. Start a fresh demonstration with a separate database.

## Access boundaries

| Role | Intended use |
| --- | --- |
| Guest or registered customer | Own cards, payment history, top-up requests and replies |
| Analyst | Review transfers and investigations, view top-up requests |
| Admin | Manage customer access, card restrictions and top-up decisions |
| Super Admin | Manage staff and rules, run simulations and inspect technical traces |

The server checks permissions. Hiding a control in the browser is insufficient. Changes to roles should include both allowed and denied cases in [the tests](tests/test_yulduz.py).
