# Upstream provenance

Everything below `upstream/<name>/` is an **unmodified** import of the upstream tree at the pinned commit. Do not edit it in place; build our own code outside `upstream/` and update by re-importing.

| Directory | Upstream | Pin | Licence |
|---|---|---|---|
| `freqtrade/` | https://github.com/freqtrade/freqtrade | tag `2026.11` = `5defb92b6064de80c19c197f7d7668015118f4ba` (also `stable` head at import) | GPL-3.0 (`freqtrade/LICENSE`) |
| `hypergrok-trading-desk/` | https://github.com/galleonlabs/hypergrok-trading-desk | `main` = `32f200271ac5edf81e8b012a0c998285252ded2c` (after v1.10.0) | MIT (`hypergrok-trading-desk/LICENSE`, credit in its `ATTRIBUTION.md`) |

## Verification (2026-12-01)

Imported with `git subtree add --squash` (trees are committed as objects, so this repo's `.gitignore` rules such as `user_data/` and `*.log` do not drop upstream files).

| Tree | Upstream tree hash | Imported tree hash | Files |
|---|---|---|---|
| freqtrade | `5c318d5e4e4fd405d26bc9c6fe311d4a40016c96` | identical | 776 |
| hypergrok-trading-desk | `923b12fc9c350e272d97a9193a4555498f463f71` | identical | 145 |

Re-check: `git rev-parse HEAD:upstream/<name>` must equal the upstream commit's `^{tree}`.

## Updating

`git subtree pull --prefix=upstream/<name> --squash <repo> <ref>`

## Licence note

Freqtrade is GPL-3.0 and HyperGrok is MIT. They are kept in separate directories, each with its own licence file. Decide the licence of any combined or derived code before distributing it.

## Clone settings

Use `core.autocrlf=false` in this repository. With `autocrlf=true`, a checkout would rewrite line endings and the working files would no longer match the pinned trees.
