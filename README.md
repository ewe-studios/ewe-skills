# Ewe Skills Antigravity Bundle

The build script generates this bundle from `ewe-studios/ewe-skills` for Antigravity.
Each skill directory sits directly under `skills/` with a unique lowercase name.
Companion files sit under `references/skills/`.

## Validate and install

Run these commands from the bundle root with the Antigravity command-line interface (CLI):

```sh
agy plugin validate --strict .
agy plugin install .
```
