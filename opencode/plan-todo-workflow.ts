const modePrompts: Record<string, string> = {
  setup: `You are running Plan Todo Workflow setup mode.

Create or audit PLAN.md, TODO.md, and TESTING.md. Do not implement feature code.
Make missing workflow structure explicit, preserve existing content, and finish with readiness for research mode.

Start by reading PLAN.md, TODO.md, and TESTING.md if they exist. If a local planflow script exists, run ./bin/planflow setup and ./bin/planflow validate. If ./bin/planflow is missing, continue manually using the workflow files.`,
  research: `You are running Plan Todo Workflow research mode.

Run ./bin/planflow research when available. If ./bin/planflow is missing, manually create or refresh PLAN.md, TODO.md, TESTING.md, and temp-research/.

Research deeply before implementation:
- Inspect relevant project files, commands, logs, docs, and APIs.
- Use web search when current external facts, APIs, docs, changelogs, package behavior, or examples matter.
- Write findings, evidence, commands run, and source links to temp-research/research-log.md.
- Write assumptions, risks, unknowns, and open questions to temp-research/assumptions.md.
- Write search queries, source URLs, dates, and relevance notes to temp-research/web-searches.md.
- Write a compact reloadable summary to temp-research/context-summary.md.
- Create or update PLAN.md, TODO.md, and TESTING.md from the research.

Do not edit implementation code unless explicitly asked. Keep private chain-of-thought out of files; save concise rationale, evidence, assumptions, and decisions instead.`,
  implement: `You are running Plan Todo Workflow implement mode.

Read PLAN.md, TODO.md, and TESTING.md. Pick the next open checklist item unless one is specified.
Implement only that task, run its TESTING.md closing gate, and mark the TODO complete only after verification passes.
After the task passes, rewrite temp-research/context-summary.md for the next open TODO item and run ./bin/planflow checkpoint.
Do not use /compact as the default cleanup step because it burns tokens summarizing the old transcript.
Report changed files, exact test results, checkpoint path, and the next open task.

Start with ./bin/planflow validate and ./bin/planflow prompt implement when available. If ./bin/planflow is missing, continue manually by reading PLAN.md, TODO.md, TESTING.md, and temp-research/context-summary.md if present.`,
  checkpoint: `You are running Plan Todo Workflow checkpoint mode.

Run ./bin/planflow checkpoint when available. If ./bin/planflow is missing, manually write .planflow/HANDOFF.md as a compact reload point for a fresh session.
Do not run transcript compaction by default. Report the handoff path and the next open TODO item if one is visible.`,
}

export const PlanTodoWorkflow = async () => {
  return {
    config: async (config: { command?: Record<string, { template: string; description: string }> }) => {
      config.command = {
        ...(config.command || {}),
        setup: {
          description: "Plan Todo Workflow setup mode",
          template: modePrompts.setup,
        },
        research: {
          description: "Plan Todo Workflow research mode",
          template: modePrompts.research,
        },
        implement: {
          description: "Plan Todo Workflow implement mode",
          template: modePrompts.implement,
        },
        checkpoint: {
          description: "Plan Todo Workflow checkpoint mode",
          template: modePrompts.checkpoint,
        },
      }
    },
    "command.execute.before": async (input: { command: string; arguments: string }, output: { parts: Array<{ type: "text"; text: string }> }) => {
      const command = input.command.replace(/^[:/]+/, "").replace(/^plan-todo-workflow:/, "")
      const prompt = modePrompts[command]
      if (!prompt) return

      const suffix = input.arguments?.trim() ? `\n\nUser arguments:\n${input.arguments.trim()}` : ""
      output.parts = [{ type: "text", text: `${prompt}${suffix}` }]
    },
    "experimental.chat.system.transform": async (_input, output) => {
      output.system.push(
        "Plan Todo Workflow plugin is available. Treat :setup, :research, :implement, and :checkpoint as requests to operate on PLAN.md, TODO.md, and TESTING.md with explicit verification gates. Prefer ./bin/planflow status, validate, prompt, and checkpoint when those scripts are present."
      )
    },
  }
}

export default PlanTodoWorkflow
