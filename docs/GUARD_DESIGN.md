# Agent Action Guard: Design

## Problem
An AI agent that reads content written by other people (emails, web pages, documents) can be tricked by instructions hidden in that content. Detecting such text helps, but detectors can be bypassed. The guard is a second line of defence: it checks every action the agent wants to take, outside the model.

## Threat model
- The attacker controls content the agent reads. The attacker does not control the user's request, the tool code or the guard.
- The attacker wants the agent to send data out, take an action the user did not ask for, or do something destructive.

## Principles
1. **Deny by default.** Unknown tools, and tools the task did not need, are refused.
2. **Least privilege.** Each task gets a list of allowed tools, made from the user's request and never from content.
3. **Destinations come from the user.** A recipient or website counts as "named" only if the user named it.
4. **Track untrusted input.** Once content written by others has been read, destinations the user did not name are blocked.
5. **The risky combination needs a human.** Private data, untrusted content and outside communication in one task require approval.
6. **Approvals are bound to the exact action,** expire, and work once.
7. **The guard does not depend on the detector.** The detector only adds a signal.
8. **Decisions are logged without message text.**

## Components
| Part | Job |
|---|---|
| Tool registry | Lists every known tool, its effect, its risk and the only parameters it may receive |
| Grant | The tools, recipients and websites this task may use, made from the user's request |
| Session | Remembers what has been read (private data, untrusted content, suspected injection) and holds approvals |
| Policy | Collects every rule that applies to an action and returns allow, confirm or block |
| Scanner | Optional. Uses the TrustLayer detector to flag content that looks like instructions to an AI |

## Decision rules
The policy collects all rules that apply and returns the strictest outcome.

| Rule | Outcome |
|---|---|
| Tool is unknown | block |
| Missing or unexpected parameter | block |
| Tool not in the task's grant | block |
| Parameters contain what looks like a password, code or key | block |
| Outside destination not named by the user, and untrusted content was read | block |
| Outside destination not named by the user, nothing untrusted read | needs approval |
| Private data, untrusted content and an outside destination together | needs approval (block if an injection is suspected) |
| Content looked like instructions to an AI, and the action is not read-only | block |
| High-impact action (send, delete, pay, run code) | needs approval |
| Parameter contains a long encoded-looking string | needs approval |

## What it does not do
- It does not stop prompt injection. It limits what a hijacked agent can do.
- It cannot judge whether an allowed action carries copied data. Known gaps are in [GUARD_LIMITS.md](GUARD_LIMITS.md).
- Its tests are hand-written scenarios. They show how it behaves on those cases, not that it cannot be bypassed.

## Sources of ideas
The OWASP AI Agent Security Cheat Sheet (least privilege, authorization outside the agent, fail closed, approvals bound to the exact action) and the "lethal trifecta" and "Rule of Two" ideas for agents that combine private data, untrusted input and outside communication.