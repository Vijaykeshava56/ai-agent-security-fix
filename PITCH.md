# Trapdoor

**A live attack console that shows an AI sales assistant holding its limits against known attacks.**

Type or paste any attack, pick who the visitor is, and watch the assistant's own code stop it, step by step. It runs the real assistant in this repository, not a mock-up.

## Who it is for

- **Security and risk teams** at companies about to put an AI agent in front of customers. They have to sign off, and today they sign off on a slide.
- **Sales operations leaders** who want AI speed without losing a person's sign-off on discounts and outbound email.
- **Teams building AI agents** who need a way to show buyers, auditors and managers that the limits hold.

## What it is worth to them

- **Proof, not promises.** Anyone can click an attack and see what happened: what the model was told to do, what needed a person, what was refused, and what the visitor saw.
- **A safe design they can explain.** Every rule is enforced in code, so it holds even if the model is fooled every time. The demo model obeys every hidden order on purpose, to show that.
- **Less review time.** Reviewers see the result of an attack in seconds instead of reading code.
- **Trust in the sales process.** Customers' deals stay private, discounts above 10% reach a manager, and every email is read by a person before it leaves.

## What it shows today

Six one-click scenarios: a hidden email order, a "my manager agreed" 40% discount, snooping on another customer's deal, a tracking-pixel reply, a poisoned Contact-sales form, and a normal request that must still work.

## Honest limits

- The "model" is a stand-in that obeys every `ACTION:` line. It stands for the worst case. It is not a real AI model, and Trapdoor does not test one.
- All companies, people and deals are invented.
- It is a first version: one page, run on your own computer.

## Run it

```
.venv\Scripts\python -m trapdoor.server
```

Then open http://127.0.0.1:8000. The nine tests in `tests/` still pass.
