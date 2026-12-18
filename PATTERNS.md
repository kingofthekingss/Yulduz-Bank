# Yulduz Bank · 10 design patterns

## Slide 7 · Anuar

| Pattern | What to show | Related code |
|---|---|---|
| 1. [Factory Method](app/module1_creational/account_factory.py#L46) | Delegate account creation to a specific factory. | [Debit account](app/module1_creational/account_factory.py#L69) |
| 2. [Builder](app/module2_structural/banking_facade.py#L205) | Assemble the payment one step at a time. | [Build and validate](app/module1_creational/transaction_builder.py#L127) |
| 3. [Facade](app/module2_structural/banking_facade.py#L174) | Coordinate a transfer through one method. | [Call the facade](app/bank.py#L57) |
| 4. [Proxy](app/module2_structural/account_proxy.py#L134) | Check the user role and frozen card restrictions. | [Check both accounts](app/module2_structural/banking_facade.py#L217) |
| 5. [Decorator](app/bank.py#L66) | Add 1% cashback up to $20 after approval. | [Eligible payments](app/bank.py#L149) |

## Slide 8 · Tarlan

| Pattern | What to show | Related code |
|---|---|---|
| 6. [Strategy](app/main.py#L125) | Choose a sign-in verification method. | [Compare verifiers](app/main.py#L104) |
| 7. [State](app/bank.py#L42) | Let the current card state determine valid actions. | [Card states](app/bank.py#L20) |
| 8. [Command](app/operations.py#L160) | Capture and execute a review decision. | [Run the command](app/workflows.py#L339) |
| 9. [Chain of Responsibility](app/module3_behavioral/fraud_chain.py#L88) | Stop at the first failed check or continue to the next rule. | [Order of checks](app/module3_behavioral/fraud_chain.py#L291) |
| 10. [Observer](app/module3_behavioral/notifications.py#L192) | Notify subscribers about a transaction event. | [Publish an event](app/module2_structural/banking_facade.py#L291) |

## Slide 17 · Tests

Press **Cmd + Shift + B** and choose **Yulduz Bank: Pattern demo** to run the 15 [demo tests](scripts/pattern_demo.py#L14).

Run the full suite on macOS with `.venv/bin/python -m pytest -q` from the project root.
