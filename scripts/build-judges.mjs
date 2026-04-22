import { mkdirSync, readdirSync, readFileSync, rmSync, writeFileSync } from "node:fs";
import { basename, extname, join, resolve } from "node:path";
import YAML from "yaml";

const rootDir = resolve(".");
const judgesDir = resolve(rootDir, "judges");
const outputDir = resolve(judgesDir, "generated");

mkdirSync(outputDir, { recursive: true });

for (const entry of readdirSync(outputDir, { withFileTypes: true })) {
  if (entry.isFile() && entry.name.endsWith(".yaml")) {
    rmSync(join(outputDir, entry.name));
  }
}

function applyTemplateVariables(text) {
  return text
    .replaceAll("{prompt}", "{{input}}")
    .replaceAll("{response}", "{{output}}")
    .replaceAll("{expected_fact}", "{{ideal}}")
    .replaceAll("{expected}", "{{expected}}")
    .replaceAll("{rubric}", "{{rubric}}");
}

function combinePromptParts(definition, replacements = {}) {
  const parts = [definition.system_prompt, definition.evaluation_template]
    .filter(Boolean)
    .map((part) => {
      let rendered = applyTemplateVariables(part.trim());
      for (const [from, to] of Object.entries(replacements)) {
        rendered = rendered.replaceAll(from, to);
      }
      return rendered;
    });

  return parts.join("\n\n");
}

function buildAnswerRelevanceJudge(definition) {
  return {
    options: {
      provider: {
        text: {
          id: definition.text_model,
          config: {
            temperature: definition.temperature ?? 0,
          },
        },
        embedding: {
          id: definition.embedding_model,
        },
      },
      rubricPrompt: combinePromptParts(definition),
    },
    assert: [
      {
        type: "answer-relevance",
        threshold: definition.pass_threshold ?? 0.6,
      },
    ],
  };
}

function buildFactualityJudge(definition) {
  return {
    options: {
      provider: {
        id: definition.model,
        config: {
          temperature: definition.temperature ?? 0,
        },
      },
      factuality: definition.category_scores ?? {
        subset: 1,
        superset: 1,
        agree: 1,
        disagree: 0,
        differButFactual: 1,
      },
      // Promptfoo factuality prompts expose the model answer as {{completion}},
      // not {{output}}.
      rubricPrompt: combinePromptParts(definition, { "{{output}}": "{{completion}}" }),
    },
  };
}

function buildLlmRubricJudge(definition) {
  return {
    options: {
      provider: {
        id: definition.model,
        config: {
          temperature: definition.temperature ?? 0,
        },
      },
      rubricPrompt: combinePromptParts(definition),
    },
  };
}

function buildPromptfooPartial(definition) {
  switch (definition.assertion_type) {
    case "answer-relevance":
      return buildAnswerRelevanceJudge(definition);
    case "factuality":
      return buildFactualityJudge(definition);
    case "llm-rubric":
      return buildLlmRubricJudge(definition);
    default:
      throw new Error(`Unsupported assertion_type: ${definition.assertion_type}`);
  }
}

for (const entry of readdirSync(judgesDir, { withFileTypes: true })) {
  if (!entry.isFile() || extname(entry.name) !== ".yaml") {
    continue;
  }

  const inputPath = join(judgesDir, entry.name);
  const outputPath = join(outputDir, `${basename(entry.name, ".yaml")}.promptfoo.yaml`);
  const definition = YAML.parse(readFileSync(inputPath, "utf-8"));
  const partial = buildPromptfooPartial(definition);

  writeFileSync(outputPath, YAML.stringify(partial), "utf-8");
}
