# x211

This project includes a minimal `promptfoo` setup for local LLM evaluation.

## Project Structure

```text
promptfooconfig.yaml  Project-level Promptfoo config
testdata/             Promptfoo eval YAML files grouped by test type
docs/notes/           Daily notes and setup notes
scripts/              Helper scripts
```

## Setup

```bash
npm install
```

## Open the Promptfoo UI

```bash
npx promptfoo view
```

Open:

```text
http://localhost:15500/
```

`promptfoo view` uses port `15500` by default.

## Run the factuality eval

```bash
npx promptfoo eval -c testdata/factuality/factuality01.yaml
```

After the eval completes successfully, it should appear in the UI at:

```text
http://localhost:15500/eval
```

This flow is designed to work directly with the default Promptfoo CLI:

```bash
npx promptfoo view
npx promptfoo eval -c testdata/factuality/factuality01.yaml
```
