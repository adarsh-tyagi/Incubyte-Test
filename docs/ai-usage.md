# AI-assisted development record

## Phase 1 | Product framing

**Tool used:** OpenAI Codex in ChatGPT Work Mode.

The initial request asked Codex to read the supplied assessment, plan the solution, keep files in the project folder and leave Git operations to the project owner. The follow-up instruction was "execute phase 1".

Codex extracted text from all three pages of the supplied PDF, proposed the product scope and wrote the [requirements](../REQUIREMENTS.md), [implementation plan](implementation-plan.md) and [architecture](architecture.md).

| Question | Proposed decision | How to check it |
| --- | --- | --- |
| How can HR answer compensation questions? | Use filters, grouped reports and pay bands. AI assists development. A chatbot adds no necessary capability for these queries. | Demonstrate the median for a selected country, title and level. |
| How should salaries in different currencies be compared? | Preserve original amounts and convert with a dated synthetic rate snapshot. | Check the mixed-currency example in the architecture notes by hand and in tests. |
| How should revisions affect payroll? | Derive current pay from the latest applicable history entry. | Add a second entry and confirm the older amount is excluded. |
| How much infrastructure is justified? | Begin with one FastAPI application and PostgreSQL. | Measure the directory and report queries with 10,000 seeded employees. |

These are design proposals. Phase 1 contains documentation only. Application tests, performance measurements and deployment checks remain pending.

For subsequent phases, record the task or prompt, AI suggestion, changes made during review, verification performed and any remaining limitations. Omit credentials and personal data.
