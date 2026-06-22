const modePrompts: Record<string, string> = {
  setup: `You are running Plan Todo Workflow setup mode.

Create or audit PLAN.md, TODO.md, and TESTING.md. Do not implement feature code.
Make missing workflow structure explicit, preserve existing content, and finish with readiness for research mode.

Start by reading PLAN.md, TODO.md, and TESTING.md if they exist. If a local planflow script exists, run ./bin/planflow setup and ./bin/planflow validate.`,
  research: `You are running Plan Todo Workflow research mode.

Read PLAN.md, TODO.md, and TESTING.md. Pick the next open checklist item unless one is specified.
Gather the exact code, docs, commands, assumptions, and risks needed for implementation. Do not edit implementation code unless explicitly asked.

Start with ./bin/planflow status and ./bin/planflow prompt research when available.`,
  implement: `You are running Plan Todo Workflow implement mode.

Read PLAN.md, TODO.md, and TESTING.md. Pick the next open checklist item unless one is specified.
Implement only that task, run its TESTING.md closing gate, and mark the TODO complete only after verification passes.
Report changed files, exact test results, and the next open task.

Start with ./bin/planflow validate and ./bin/planflow prompt implement when available.`,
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
        "Plan Todo Workflow plugin is available. Treat :setup, :research, and :implement as requests to operate on PLAN.md, TODO.md, and TESTING.md with explicit verification gates. Prefer ./bin/planflow status, validate, and prompt when those scripts are present."
      )
    },
  }
}

export default PlanTodoWorkflow
