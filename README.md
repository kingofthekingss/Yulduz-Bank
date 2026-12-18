# Yulduz Bank

[![Tests](https://github.com/kingofthekingss/Yulduz-Bank/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/kingofthekingss/Yulduz-Bank/actions/workflows/tests.yml)

A customer sends a transfer from a phone. A bank analyst sees a live alert on a laptop, checks which rule stopped the payment and asks the customer to confirm what happened. Yulduz Bank lets you follow both sides of that investigation from the same local server.

**IITU · SFT6212 Design Pattern · Topic 23 · Online Banking and Fraud Detection System**

[Download ZIP](https://github.com/kingofthekingss/Yulduz-Bank/archive/refs/heads/main.zip) · [Quick start](#quick-start) · [Live demo](#live-demo) · [UML diagrams](#uml-and-architecture-diagrams) · [Architecture](docs/architecture.md) · [Security](SECURITY.md)

> [!IMPORTANT]
> This is a classroom simulator. Use fictional names, disposable passwords and virtual funds. Keep the server on your computer or a trusted private network.

## Features

- **Accounts and cards.** New customers and guests start with a debit card ($15,000) and a credit card ($2,500). Select **My cards → Open card** to add a debit, credit or multi-currency card with a zero balance. The demo also includes a multi-currency card and a frozen debit card. Freeze a card, check its status and review receipts.
- **Transfers.** Move funds between your own cards or send USD to another profile by login or 12-digit number. Both customers see the same transaction reference.
- **Top-ups.** Request a credit to an active card. Staff can approve it or decline with a reason.
- **Sign-in.** Registered customers can enable authenticator-based MFA and save a single-use backup code. Phone guests have a separate sign-in flow.
- **Fraud checks.** Inspect the balance, amount limit, location and device/time checks in order. Staff can distinguish a rejected payment from confirmed fraud.
- **Investigations.** Assign a case, set priority, ask for a customer response, classify the outcome and review its timeline.
- **Live monitoring.** WebSocket updates refresh open dashboards. The simulator can generate synthetic risk signals for a demonstration.

## Quick start

Use **Python 3.12**. Download and extract the [source ZIP](https://github.com/kingofthekingss/Yulduz-Bank/archive/refs/heads/main.zip), then open a terminal in the folder containing `serve.py`. Alternatively, use Git.

```sh
git clone https://github.com/kingofthekingss/Yulduz-Bank.git
cd Yulduz-Bank
```

Choose one set of commands below. The first setup needs internet access for Python packages. The UI assets ship with the repository. No Node.js build or separate database server is required.

### Windows

Install [Python for Windows](https://www.python.org/downloads/windows/) with the Python launcher. Run in PowerShell.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe serve.py --local
```

### macOS

Install [Python for macOS](https://www.python.org/downloads/macos/) and run in Terminal.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python serve.py --local
```

For a **phone demo**, [Start-Yulduz.command](Start-Yulduz.command) also sets up the environment and opens the staff console with LAN access. Stop any local-only server first.

### Linux

Install Python 3.12 with `venv` support. On Ubuntu 24.04 the packages are `python3.12` and `python3.12-venv`.

```sh
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python serve.py --local
```

### First sign-in

| Page | What to do |
| --- | --- |
| [Customer](http://127.0.0.1:8012/) | Create a profile or select the built-in demo. Use a registered profile to try MFA. |
| [Staff](http://127.0.0.1:8012/admin) | On first launch, create the Super Admin with a login of at least 3 characters and a password of at least 8. There is no shared password. |
| [Presentation](http://127.0.0.1:8012/admin#presentation) | Sign in as Super Admin to open the 12-slide walkthrough and print it to PDF. |

Both interfaces support English and Russian. Use the EN or RU button to switch languages. The browser remembers your choice. Customer and staff accounts are separate. Stop the server with `Ctrl+C`. Restart with the last command for your OS.

## Live demo

For one computer, keep `--local` and open the customer and staff pages. For two customer profiles, use separate browser profiles or a private window.

**To add a phone**, stop the server, connect both devices to the same trusted Wi-Fi and run the last command again **without** `--local`. In the staff console, open Monitoring (Мониторинг), enable sound if desired, then click the QR icon in the toolbar and scan the code. The terminal also prints the phone URL ending in `/join`. Enter fictional guest details. Staff access stays on the host computer.

Monitoring groups transfer attempts over 7 or 30 days and excludes top-ups from both charts. Staff decisions take precedence over automatic labels. Scores of 70 or more indicate high risk. Scores of 50–69 and customer reports indicate suspicion. Only a staff decision confirms fraud. The amount at risk includes suspicious and high-risk attempts, even if declined. Critical alerts show the latest three distinct transfers with high risk, confirmed fraud or critical case priority across the available log, excluding cleared cases.

| Step | Action | Expected result |
| --- | --- | --- |
| 1 | Start with a fresh guest. Send $500 from debit card 1001 to Daniyar. | The payment succeeds. The starting $15,000 balance covers the next attempt. |
| 2 | Send $12,500 from the same card with the default $10,000 limit. | The balance check passes. The amount rule stops the payment and the staff console receives an alert. |
| 3 | Open Investigations (Расследования), assign the case and request confirmation. | The sender can reply from the receipt. The reply returns the case to investigation. |
| 4 | Review the reply and record the outcome. | The case timeline changes. Classification alone does not refund or repeat a payment. |

A limit breach is a reason to investigate. It does not prove fraud. To demonstrate a bank freeze, freeze the guest's **card** and try a small transfer. Release the card from the staff console afterwards.

If the phone cannot connect, check that the terminal printed a LAN address, both devices can communicate and the firewall permits Python on the private network. After a Wi-Fi change, scan the new QR code. Guest sessions last up to eight hours. Signing in as a new guest creates a new profile.

### Quick scenarios

As Super Admin, open **Simulator → Run All Scenarios** or select an individual example. Each scenario starts with a fresh $15,000 debit account and the default limits. Expand a result to see the score and the checks in order. The five examples cover approval, insufficient funds, the transfer limit, a high-risk IP and a new device at night. Quick runs leave balances and history unchanged. Manual transfers use the current rules and update the demo profile.

## UML and architecture diagrams

Browse the [diagram files](diagrams) or see how the [ten design patterns](docs/architecture.md#ten-gof-patterns) map to the code. Expand any section to view its diagram.

```mermaid
flowchart LR
    Customer[Customer browser] --> API[FastAPI]
    Staff[Local staff console] --> API
    API --> Bank[Banking facade and fraud rules]
    API --> Cases[Transfers and case management]
    Cases --> Bank
    API --> DB[(SQLite)]
    DB -. revision .-> Live[WebSocket observer]
    Live -. refresh .-> Customer
    Live -. refresh .-> Staff
```

<details>
<summary><strong>Class diagram</strong></summary>

Account factories create accounts. The transfer facade coordinates access checks, fraud rules and notifications.

```mermaid
classDiagram
    AccountInterface <|-- Account
    AccountInterface <|-- AccountAccessProxy
    AccountAccessProxy --> Account : protects
    Account <|-- DebitAccount
    Account <|-- CreditAccount
    Account <|-- MultiCurrencyAccount
    AccountFactory <|-- DebitAccountFactory
    AccountFactory <|-- CreditAccountFactory
    AccountFactory <|-- MultiCurrencyAccountFactory
    DebitAccountFactory ..> DebitAccount : creates
    CreditAccountFactory ..> CreditAccount : creates
    MultiCurrencyAccountFactory ..> MultiCurrencyAccount : creates
    Cashback o-- Transfer : wraps
    Transfer --> BankingFacade : execute_transfer
    BankingFacade ..> AccountFactory
    BankingFacade ..> AccountAccessProxy
    BankingFacade ..> TransactionBuilder
    TransactionBuilder ..> Transaction : builds
    BankingFacade --> FraudHandler
    FraudHandler --> FraudHandler : next
    FraudHandler <|-- BalanceCheckHandler
    FraudHandler <|-- AmountLimitHandler
    FraudHandler <|-- GeoLocationHandler
    FraudHandler <|-- DeviceAndTimeHandler
    BankingFacade --> TransactionEventManager
    TransactionEventManager o-- NotificationObserver
    NotificationObserver <|-- SMSNotificationObserver
    NotificationObserver <|-- EmailNotificationObserver
    NotificationObserver <|-- SecurityTeamObserver
    class Authenticator {
      +verify(c,u,code)
    }
    class Backup {
      +verify(c,u,code)
    }
    class Active {
      +transition(card,action)
    }
    class Frozen {
      +transition(card,action)
    }
    class Closed {
      +transition(card,action)
    }
    class ReviewCommand {
      +execute(c,req,actor,login,w)
    }
    class CardCommand {
      +execute(c,req,actor,login,w)
    }
    class WebSocketObserver {
      +run()
    }
```

[Mermaid source](diagrams/class_diagram.mmd) · [Full-size image](diagrams/class_diagram.png)

</details>

<details>
<summary><strong>Peer transfer sequence</strong></summary>

A change to the recipient number cancels the request. Approved transfers update both profiles in one transaction.

```mermaid
sequenceDiagram
    actor Sender
    participant API as FastAPI
    participant Flow as workflows.py
    participant Bank as bank.transfer
    participant Core as BankingFacade
    participant DB as SQLite
    participant WS as WebSocketObserver
    actor Staff
    Sender->>API: Confirm USD transfer and routing number
    API->>DB: BEGIN IMMEDIATE
    API->>Flow: peer_transfer and resolve
    alt Routing number changed
        Flow-->>API: Conflict
        API->>DB: Roll back
        API-->>Sender: HTTP 409
    else Recipient confirmed
        Flow->>Bank: Use temporary destination alias
        Bank->>Core: execute_transfer
        Core->>Core: Build transaction and check proxy access
        opt Access granted
            Core->>Core: Run handlers until first failure or completion
        end
        Core-->>Bank: Decision and trace
        Bank-->>Flow: Transfer result
        opt Approved
            Flow->>DB: Save recipient credit and matching receipt
        end
        API->>DB: Save sender and log decision
        API->>DB: Commit
        API-->>Sender: Receipt
        WS->>DB: Check log revision
        WS-->>Staff: Signal change
        Staff->>API: Refresh authorized data
    end
```

[Mermaid source](diagrams/sequence_diagram.mmd) · [Full-size image](diagrams/sequence_diagram.png)

</details>

<details>
<summary><strong>Top-up and investigation sequences</strong></summary>

Staff decide funding requests and follow up on reported transfers.

```mermaid
sequenceDiagram
    actor Customer
    participant API as FastAPI
    participant Flow as workflows.py
    participant DB as SQLite
    actor Staff
    Customer->>API: Request top-up
    API->>Flow: request_topup
    Flow->>DB: Record pending request
    Staff->>API: Approve or reject
    API->>Flow: decide_topup
    alt Already decided
        Flow-->>API: HTTP 409
    else Approved and active
        Flow->>DB: Record credit once
    else Rejected
        Flow->>DB: Record reason without credit
    end
    Customer->>API: Report a transfer
    API->>Flow: report and ensure_case
    Staff->>API: Assign case and ask question
    API->>Flow: review with current version
    Flow->>DB: ReviewCommand and case history
    Customer->>API: Reply
    API->>Flow: respond
    Flow->>DB: Resume investigation
    Staff->>API: Submit classification and close case
    API->>Flow: review
    Flow->>DB: Record final decision
```

[Mermaid source](diagrams/review.mmd) · [Full-size image](diagrams/review.png)

</details>

<details>
<summary><strong>Investigation states</strong></summary>

A case can wait for a reply, close with a decision or reopen for further review.

```mermaid
stateDiagram-v2
    [*] --> Open: Alert or report
    Open --> Investigating: Assign
    Investigating --> Waiting: Ask sender
    Waiting --> Investigating: Sender replies
    Investigating --> Fraud: Confirmed fraud
    Investigating --> FalsePositive: Rule triggered in error
    Investigating --> Closed: Normal activity
    Fraud --> Closed: Record decision
    FalsePositive --> Closed: Record decision
    Closed --> Investigating: Reopen
```

[Mermaid source](diagrams/case_lifecycle.mmd)

</details>

<details>
<summary><strong>Application components</strong></summary>

The two browser interfaces use different API routes and receive refresh signals over WebSockets.

```mermaid
flowchart TB
    subgraph Clients
        Phone[Guest phone]
        Browser[Registered customer]
        Desk[Staff console on host]
    end
    subgraph Server
        Main[Customer API · main.py]
        Ops[Staff API · operations.py]
        Flow[Profile and case workflows]
        Bank[Card and transfer services]
        Facade[BankingFacade]
        Events[WebSocketObserver]
    end
    Phone --> Main
    Browser --> Main
    Desk --> Ops
    Main --> Flow
    Ops --> Flow
    Flow --> Bank
    Main --> Bank
    Bank --> Facade
    Main --> DB[(SQLite)]
    Ops --> DB
    Flow --> DB
    DB -. revision .-> Events
    Events -. refresh .-> Desk
    Events -. refresh .-> Browser
    Events -. refresh .-> Phone
```

[Mermaid source](diagrams/components.mmd)

</details>

<details>
<summary><strong>Workflow map</strong></summary>

Follow a request from the HTTP handlers to the classes that implement each action.

```mermaid
flowchart TB
 Customer[Customer browser] --> Main[main.py]
 Staff[Staff console] --> Ops[operations.py]
 Main --> Auth{factor}
 Auth --> Authenticator
 Auth --> Backup
 Main --> Flow[workflows.py]
 Ops --> Flow
 Flow --> Peer[resolve and peer_transfer]
 Flow --> Top[request_topup and decide_topup]
 Flow --> Case[report, review and respond]
 Case --> ReviewCommand
 Ops --> CardCommand
 CardCommand --> Change[bank.change]
 Change --> Active
 Change --> Frozen
 Change --> Closed
 Peer --> Service[bank.transfer]
 Service --> Transfer
 Service --> Cashback
 Cashback --> Transfer
 Transfer --> BankingFacade
 Main --> DB[(SQLite)]
 Flow --> DB
 Ops --> DB
 DB -->|log revision| WebSocketObserver
 WebSocketObserver -->|refresh signal| Staff
 WebSocketObserver -->|own changes| Customer
```

[Mermaid source](diagrams/yulduz.mmd)

</details>

<details>
<summary><strong>Database relationships</strong></summary>

SQLite records link profiles to sessions, routes, devices and investigations.

```mermaid
erDiagram
    profiles ||--o{ sessions : opens
    profiles ||--o{ routes : owns
    profiles ||--o{ cases : reports
    profiles ||--o{ devices : uses
    staff ||--o{ desk : opens
    profiles {
        text login PK
        text data
    }
    sessions {
        text id PK
        text login
        real expires
    }
    routes {
        text number PK
        text login
        text card
    }
    cases {
        integer id PK
        text ref UK
        text customer
        text data
    }
    staff {
        text name PK
        text role
    }
    desk {
        text id PK
        text name
    }
    devices {
        text login
        text device
    }
```

[Mermaid source](diagrams/data_model.mmd)

</details>

### Source files

| Path | Responsibility |
| --- | --- |
| [serve.py](serve.py) | Local startup, network selection and port binding |
| [app/main.py](app/main.py) | FastAPI endpoints, customer sessions, MFA and database transactions |
| [app/bank.py](app/bank.py) | Cards, balances, currency conversion and rewards |
| [app/operations.py](app/operations.py) | Staff roles, rules, audit log and live updates |
| [app/workflows.py](app/workflows.py) | Recipient lookup, transfers, top-ups and investigations |
| [static/ui](static/ui) | Browser interface, styles, fonts and icons |
| [legacy](legacy) · [diagrams](diagrams) | Original implementation and design references |

## Tests

[Browse all ten patterns](PATTERNS.md) in slide order. On macOS, open [Open-Patterns.command](tools/patterns/Open-Patterns.command) from a local checkout to start the VS Code pattern navigator. Select a pattern to open the matching Python implementation.

Run `node --test tests/inbox.test.cjs` to check English and Russian inbox messages and live alerts.

With the project environment activated, run `python -m scripts.pattern_demo` or select **Terminal → Run Build Task → Yulduz Bank: Pattern demo** in VS Code.

Run from the project root after setup.

```powershell
# Windows
.\.venv\Scripts\python.exe -m pytest -q
```

```sh
# macOS and Linux
.venv/bin/python -m pytest -q
```

The [test suite](tests) covers pattern behavior, API integration, roles, live events and customer workflows. [GitHub Actions](.github/workflows/tests.yml) runs it on all three operating systems with Python 3.12.

## Limits and data

- SQLite stores local profiles and history in `yulduz.sqlite3`. Set `YULDUZ_DB` to select another database and `YULDUZ_PORT` to change the default port, 8012.
- Balances use USD. Simulated contact payouts support USD, EUR, GBP and KZT at fixed rates with a 1.5% exchange fee. Eligible credit card payments to contacts earn 1% cashback capped at $20.
- SMS, email and security team notifications are simulated. Live alerts require an open browser. There is no external payment provider.
- Read the [security policy](SECURITY.md) before sharing access or reporting a concern.

## Help and credits

Use [Issues](https://github.com/kingofthekingss/Yulduz-Bank/issues) for non-sensitive questions. See [Contributing](CONTRIBUTING.md) for the review checklist.

Yulduz Bank extends the [original course project](https://github.com/Tarlimo/online-banking-fraud-detection/tree/dbbcb4bb3cf1ea9550c37ec4f5d21bcc52ec15e5). The interface bundles [Manrope](static/ui/MANROPE-LICENSE) and [Lucide](static/ui/LUCIDE-LICENSE) under their respective licenses.
