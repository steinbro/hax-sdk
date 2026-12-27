# hax SDK for Workshop

This SDK provides [hax](https://github.com/OleksandrChekhovskyi/hax), a minimalist
terminal coding agent written in C, inside a
[Canonical Workshop](https://github.com/canonical/workshop). The binary is compiled from
the upstream source release when the SDK is built, so it runs against the workshop's
own system libraries. The `hax` command on the workshop's `PATH` requests API keys
from the host keyring through `secret` plugs, one per hosted provider, which keeps
the keys out of the project and the workshop. Configuration, remembered provider
selections, sessions, and logins persist on the host across workshop updates.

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
attributes. The slot's name is the workshop author's choice, not a plug of the hax
SDK: the keyring item is identified by its attributes, and the `hax:openai-api-key`
plug — one of the SDK's provider plugs — is connected to that slot by hand after the
workshop is launched. The `hax` wrapper requests the value from it whenever hax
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
workshop connect dev/hax:openrouter-api-key dev/system:hax-api-key
workshop connections dev
```

The last command lists the pair as connected. A `workshop refresh` keeps the
connection while the slot's attributes stay the same; repeat `workshop connect` after
`workshop restore`, or after removing and launching the workshop again.
`workshop disconnect dev/hax:openai-api-key` stops the wrapper from requesting the key.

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

hax reads each hosted provider's key from its own environment variable, and this SDK
exposes one `secret` plug per variable. Connect the plug for the provider the workshop
intends to use, and the `hax` wrapper exports the connected key to that provider's
variable:

| Plug | Variable | Provider |
| --- | --- | --- |
| `openai-api-key` | `OPENAI_API_KEY` | `openai` |
| `anthropic-api-key` | `ANTHROPIC_API_KEY` | `anthropic` |
| `openrouter-api-key` | `OPENROUTER_API_KEY` | `openrouter` |
| `opencode-api-key` | `OPENCODE_API_KEY` | `opencode-zen`, `opencode-go` |
| `deepseek-api-key` | `DEEPSEEK_API_KEY` | `deepseek` |

For example, to authenticate with the `anthropic` provider, store its key and connect
the `anthropic-api-key` plug:

```bash
secret-tool store --label="hax API key" --collection=default service hax account dev
workshop connect dev/hax:anthropic-api-key dev/system:hax-api-key
hax --provider anthropic
```

Only the connected plugs answer the wrapper's request, so a key is exported only for
the provider the workshop configured. The
[hax provider documentation](https://github.com/OleksandrChekhovskyi/hax/blob/master/docs/providers.md)
lists the variable each provider reads. The `codex` provider authenticates with a
ChatGPT login through `/login` instead of an API key, and local providers such as
`llama.cpp` and `ollama` need no key, so hax works without connecting a plug at all.
For a model served on the host by an Ubuntu inference snap, see
[Use the host's inference snap](#use-the-hosts-inference-snap).

A key that is already set in the environment takes precedence over the plug, so you
can also pass one for a single command without a slot or a connection:

```bash
OPENAI_API_KEY=$(secret-tool lookup service hax account dev) \
  workshop exec --env OPENAI_API_KEY dev -- hax --provider openai
```

Pass only the variable's name to `--env`, never its value: a value typed on the
command line stays in the shell history.

### Use the host's inference snap

hax can also run against a model served on the host by an Ubuntu inference snap
— Canonical's Inference Manager (`inference`), or a standalone model snap such
as `gemma4` — with no API key and nothing to install inside the workshop. A
`tunnel` connection exposes the host endpoint inside the workshop at a loopback
address:

```yaml
# workshop.yaml
name: dev
base: ubuntu@26.04
sdks:
  - name: hax
    channel: latest/edge
    plugs:
      inference:
        interface: tunnel
        endpoint: localhost:8400       # where hax reaches the tunnel
  - name: system
    slots:
      inference:
        interface: tunnel
        endpoint: localhost:8400       # the host's Inference Manager proxy

actions:
  # workshop run dev hax -p "summarize the changes"
  hax: hax "$@"
```

Launch the workshop and connect the tunnel once by hand; slots on the host are
never connected automatically, but the connection survives `workshop refresh`:

```bash
workshop launch dev
workshop connect dev/hax:inference dev/system:inference
```

The `hax` wrapper exports `HAX_OPENAI_BASE_URL=http://127.0.0.1:8400/v1`
whenever that endpoint answers — unless the variable is already set — and
names the provider `local inference` in the pickers, so a plain `hax` inside
the workshop already knows to use the host's models. hax auto-selects the
endpoint when it is the only available provider; pick the model with
`/model` or `--model`:

```bash
workshop run dev hax --model gemma4/gemma4-e4b -p "list the TODOs"
```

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

### `openai-api-key`, `anthropic-api-key`, `openrouter-api-key`, `opencode-api-key`, `deepseek-api-key`

- Interface: `secret`
- Purpose: Each of these plugs carries the API token of one hosted hax provider, and
  the `hax` wrapper exports it to the variable that provider reads:

  | Plug | Variable | Provider |
  | --- | --- | --- |
  | `openai-api-key` | `OPENAI_API_KEY` | `openai` |
  | `anthropic-api-key` | `ANTHROPIC_API_KEY` | `anthropic` |
  | `openrouter-api-key` | `OPENROUTER_API_KEY` | `openrouter` |
  | `opencode-api-key` | `OPENCODE_API_KEY` | `opencode-zen`, `opencode-go` |
  | `deepseek-api-key` | `DEEPSEEK_API_KEY` | `deepseek` |

  When the variable is not set, the wrapper runs `workshopctl get-secret
  hax.<plug>` for each plug and exports the values of the connected ones, so
  connect only the plugs for the providers the workshop intends to use. While a
  plug is connected, any process in the workshop can request the value the same
  way, and every command that hax runs inherits the exported variable.
  Disconnecting a plug prevents new requests, but cannot withdraw a value that a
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
