# Yulduz Bank architecture

[Project overview](../README.md) · [Security boundaries](../SECURITY.md) · [Workflow tests](../tests/test_workflows.py)

One Python process serves the browser UI, HTTP API and WebSocket connections. SQLite stores the state. The phone and laptop must connect to the same process to share a demonstration.

## 1. Component structure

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

[serve.py](../serve.py) selects loopback and, optionally, one private network address. [main.py](../app/main.py) opens the database transaction. [operations.py](../app/operations.py) installs staff and live routes. [workflows.py](../app/workflows.py) shares the connection across related updates.

## 2. Class structure

The diagram focuses on the transfer path. The facade coordinates account access and the fraud pipeline. The cashback wrapper applies only to eligible credit payments to simulated contacts.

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

### Ten GoF patterns

| Family | Pattern | Implementation and purpose |
| --- | --- | --- |
| Creational | Factory Method | [AccountFactory](../app/module1_creational/account_factory.py) lets concrete factories choose the account type. |
| Creational | Builder | [TransactionBuilder](../app/module1_creational/transaction_builder.py) assembles transaction details in stages. |
| Structural | Facade | [BankingFacade](../app/module2_structural/banking_facade.py) coordinates an operation through one entry point. |
| Structural | Proxy | [AccountAccessProxy](../app/module2_structural/account_proxy.py) checks permissions and records account access. |
| Structural | Decorator | [Cashback](../app/bank.py) wraps a transfer and rewards an approved payment. |
| Behavioral | Chain of Responsibility | [FraudHandler](../app/module3_behavioral/fraud_chain.py) delegates to the next check when processing can continue. |
| Behavioral | Observer | [TransactionEventManager](../app/module3_behavioral/notifications.py) distributes transaction events to simulated channels. |
| Behavioral | Strategy | [Authenticator and Backup](../app/main.py) provide alternative second-factor checks. |
| Behavioral | State | [Active, Frozen and Closed](../app/bank.py) define valid card actions. |
| Behavioral | Command | [CardCommand and ReviewCommand](../app/operations.py) encapsulate staff actions. |

The notification observers model internal delivery channels. Separately, `WebSocketObserver` checks for database revisions. An open browser receives a signal and refreshes the data permitted for its role.

## 3. Transfer between profiles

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

The routing number identifies a card across profiles. Local identifiers such as `DEB-1001` can repeat. The incoming receipt uses the outgoing transaction reference and carries a mirror flag so staff totals count the payment once.

## 4. Data model

This is a logical view. The links express application lookups. The schema uses JSON documents for nested records and does not declare every relationship as a SQL foreign key.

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

Cards, receipts and top-up requests live inside the profile document. The `log` table records activity and `policy` stores rule settings. A top-up credits an active card only after approval. A repeated decision on a completed request returns a conflict.

## 5. Case lifecycle

One typical investigation is shown below. Staff can also classify an operation directly. The outcome and the original movement of funds are separate records.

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

A declined transfer, a customer report, an existing review or a risk score of at least 50 qualifies for a case. Updates check the case version to prevent a stale screen from overwriting a newer decision.

## 6. Refactoring and trade-offs

Compare [the original process_transfer function](../legacy/bad_transfer.py) with [the facade](../app/module2_structural/banking_facade.py) and [the fraud handlers](../app/module3_behavioral/fraud_chain.py).

| Design decision | Benefit | Cost or alternative |
| --- | --- | --- |
| Ordered handlers | Each rule can be tested separately. The trace explains why evaluation stopped. | An inline conditional is shorter for a single rule. Order affects which reason the user sees. |
| Event observers | A new channel can subscribe independently. | Direct calls are easier to trace when there is only one recipient. |
| SQLite and profile documents | A single database transaction keeps both profiles consistent in a local demo. | Writes are serialized. A larger service would need to revisit storage and concurrency. |

**OOP and SOLID in the code.** [AccountInterface](../app/module1_creational/accounts.py) defines the abstraction. Account subclasses inherit shared balance handling and specialize fees. The proxy presents the same interface, allowing callers to use it polymorphically. The account methods encapsulate balance changes.

Each rule has a single responsibility. A new handler extends the chain without editing the others. The proxy must preserve the account contract, including documented access restrictions. Notification observers expose a small update interface. The facade accepts an injected handler, allowing tests to substitute a different pipeline.

**Example to reproduce.** With the default debit balance, send $500 and then try $12,500. The second request reaches the limit check. Try $15,000 instead and the balance check stops it earlier. Compare the traces with [the workflow tests](../tests/test_workflows.py) and [rule tests](../tests/test_yulduz.py).

## 7. Funding and review sequences

A top-up decision affects a balance. An investigation records a classification and a history of staff and customer actions. The two workflows use separate checks for conflicting writes.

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

[Workflow map](../diagrams/yulduz.mmd) · [Printable sequence](../diagrams/review.png)
