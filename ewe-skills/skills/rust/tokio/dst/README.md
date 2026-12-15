# Replay a distributed failure

Use [deterministic simulation testing](SKILL.md) when network delays, message loss or time limits make a failure hard to reproduce.
A seed is an initial value that lets a test repeat the same sequence of random choices.

## What to provide

Describe the participating services, their connections and the failure to introduce.
State the rule that must hold during recovery. Include the failing seed if you have one.

## Example request

> Disconnect the replica during a write. Restore the connection after two retries. Check that the replica stores the update exactly once.

## What to expect

1. The agent identifies the clock, network, random choices and task scheduling that affect the result.
2. It sets up simulated hosts and controls when the connection fails and recovers.
3. It checks the stored result and repeats the scenario with the same seed.
4. It reports the seed, event sequence and any difference between runs.

A real clock or an uncontrolled source of randomness can change the result between runs.
Use separate checks for behavior that depends on the real operating system or network.

See the [basic setup](examples/basic-dst-setup.md) and [simulation guides](docs/README.md).
