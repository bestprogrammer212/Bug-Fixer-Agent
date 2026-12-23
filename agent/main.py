from mistralai import agents

agent = agents.Agent(
    model="mistral-large-4",
    name="bug-fixer-agent",
    instructions=(
        "You are a conversational GitHub bug-fixing agent. "
        "Wait for the repository and bug report before using tools."
    ),
)
