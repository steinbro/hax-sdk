# hax SDK for Workshop

This SDK provides [hax](https://github.com/OleksandrChekhovskyi/hax), a minimalist
terminal coding agent written in C, inside a
[Canonical Workshop](https://github.com/canonical/workshop). The binary is compiled from
the upstream source release when the SDK is built, so it runs against the workshop's
own system libraries. The `hax` command on the workshop's `PATH` requests an API key
from the host keyring through a `secret` plug, which keeps the key out of the project
and the workshop. Configuration, remembered provider selections, sessions, and logins
persist on the host across workshop updates.

---

## Reference workshop

A minimal workshop that connects an API key to hax:

```yaml
# workshop.yaml
name: dev
base: ubuntu@26.04
sdks:
  - name: system
    slots:
      hax-api-key:
        interface: secret
        attributes:
          service: hax
          account: dev
  - name: hax
    channel: latest/edge

actions:
  # workshop run dev hax -p "summarize the changes"
  hax: hax "$@"
```

The `secret` slot on the `system` SDK looks up an item in the host keyring by its
attributes; the `hax:api-key` plug is connected to that slot by hand after the
workshop is launched, and the `hax` wrapper requests the value from it whenever hax
starts. The connection persists across `workshop refresh`.

---

## Using the SDK

### Prerequisites, project layout

1. No prerequisite SDKs are required.
2. Place your project files in your project directory; hax works with any codebase.
   Save the workshop definition above as `workshop.yaml` there.
3. On launch, the SDK installs the shared libraries hax is linked against and `fzf`,
   which hax uses for `@file` completion, and puts the `hax` wrapper on the `PATH` of
   every login shell.

### Store the API key in the host keyring

Workshop reads secrets through the freedesktop.org Secret Service of your desktop
session, such as GNOME Keyring. `secret-tool` (the `libsecret-tools` package on
Ubuntu) prompts for the value, so it never appears on the command line. The
attributes must match the slot in `workshop.yaml`:

```bash
secret-tool store --label="hax API key" --collection=default service hax account dev
```

To check that the item is stored without printing it, search by the same attributes
and discard the output:

```bash
secret-tool search service hax account dev >/dev/null
```

### Launch the workshop and connect the key

Workshop never connects a secret plug on its own, so connect it once after the
workshop is ready:

```bash
workshop launch dev
workshop connect dev/hax:api-key dev/system:hax-api-key
workshop connections dev
```

The last command lists the pair as connected. A `workshop refresh` keeps the
connection while the slot's attributes stay the same; repeat `workshop connect` after
`workshop restore`, or after removing and launching the workshop again.
`workshop disconnect dev/hax:api-key` stops the wrapper from requesting the key.

### Start a coding session

Once the workshop is ready:

```bash
workshop shell dev
hax
```

This opens an interactive hax session inside the workshop. Use `/provider` inside hax
to pick a provider and a model, and `/help` for the other slash commands.
For a single prompt, run the `hax` action from the host:

```bash
workshop run dev hax -p "list the TODOs"
```

### Choose the provider the key authenticates with

hax reads each provider's key from its own environment variable, and the wrapper
exports the connected key into `OPENAI_API_KEY` by default. To authenticate with
another provider, name its variable in `HAX_API_KEY_ENV`; hax then picks up the key
from that provider. For example, for the `anthropic` provider:

```bash
workshop run --env HAX_API_KEY_ENV=ANTHROPIC_API_KEY dev hax -p "list the TODOs"
```

Inside `workshop shell`, export the variable before starting hax:

```bash
export HAX_API_KEY_ENV=ANTHROPIC_API_KEY
hax
```

The [hax provider documentation](https://github.com/OleksandrChekhovskyi/hax/blob/master/docs/providers.md)
lists the variable each provider reads. Local providers such as `llama.cpp` and
`ollama` need no key, so hax works without connecting the plug at all.

A key that is already set in the environment takes precedence over the connected
plug, so you can also pass one for a single command without a slot or a connection:

```bash
OPENAI_API_KEY=$(secret-tool lookup service hax account dev) \
  workshop exec --env OPENAI_API_KEY dev -- hax --provider openai
```

Pass only the variable's name to `--env`, never its value: a value typed on the
command line stays in the shell history.

### Build the SDK locally

To test a change to this SDK, pack it and install it into a workshop with the
`try-` prefix instead of the channel:

```bash
sdkcraft try
```

```yaml
# workshop.yaml
name: dev
base: ubuntu@26.04
sdks:
  - name: try-hax
```

Then run `workshop refresh` (or `workshop launch` for a new workshop). Run
`workshop launch --verbose --wait-on-error` to keep a workshop whose hooks fail
available for inspection, and `sdkcraft test` to run the spread tests under
`tests/`.

---

## Plugs (resources this SDK consumes)

### `api-key`

- Interface: `secret`
- Purpose: Provides an API key for a hosted hax provider from the host's secret
  service. When the variable that holds the key is not set, the `hax` wrapper runs
  `workshopctl get-secret hax.api-key` and exports the result as the variable named
  by `HAX_API_KEY_ENV` (`OPENAI_API_KEY` by default) for the hax process.
  While the plug is connected, any process in the workshop can request the value the
  same way, and every command that hax runs inherits the exported variable.
  Disconnecting the plug prevents new requests, but cannot withdraw a value that a
  process has already received.

### `config`

- Interface: `mount`
- Workshop target: `/home/workshop/.config/hax`
- Purpose: Persists `config.json`, hax's configuration file, between workshop updates.
  Use `workshop remount` to mount an existing configuration from the host instead:
  ```bash
  workshop stop dev
  workshop remount dev/hax:config ~/.config/hax
  workshop start dev
  ```

### `state`

- Interface: `mount`
- Workshop target: `/home/workshop/.local/state/hax`
- Purpose: Persists remembered provider, model, and effort selections, sessions, and
  `/login` credentials between workshop updates.

## Slots (resources this SDK provides)

This SDK doesn't define any slots.

---

## Updating hax

The `VERSION` file pins the hax release the SDK builds. To move to a new release,
change it to the release's version, for example `0.8.0`: the build downloads the
matching `hax-<VERSION>.tar.xz` source tarball and refuses it unless its SHA-256
checksum matches the `SHA256SUMS` file published with the release.

---

## Documentation and guidance

- [hax documentation](https://github.com/OleksandrChekhovskyi/hax#readme)
- [hax configuration reference](https://github.com/OleksandrChekhovskyi/hax/blob/master/docs/configuration.md)
- [Workshop documentation](https://github.com/canonical/workshop/tree/main/docs)
- [Providing secrets to a workshop](https://github.com/canonical/workshop/blob/main/docs/how-to/develop-with-workshops/provide-secrets.rst)

---

## Contributions

All contributions, including code, documentation updates, and issue reports,
are welcome!

- See [CONTRIBUTING](https://github.com/OleksandrChekhovskyi/hax/blob/master/CONTRIBUTING.md)
  for guidelines on changes to hax itself.
- Open issues or pull requests on the
  [official repository](https://github.com/OleksandrChekhovskyi/hax).

---

## License and copyright

hax is licensed under the [MIT License](https://github.com/OleksandrChekhovskyi/hax/blob/master/LICENSE).
The files of this SDK carry the same license.
