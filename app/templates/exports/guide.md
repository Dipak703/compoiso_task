# {{ guide.app_name }}: OAuth app setup guide

**Difficulty:** {{ DIFFICULTY_LABELS[guide.verdict.difficulty] }} · **Hands-on:** {{ guide.verdict.hands_on_time }} · **Wait for review:** {{ guide.verdict.approval_wait }} · **First test connection:** {{ guide.verdict.time_to_first_test }}

{{ guide.summary }}

> **Composio:** {{ guide.composio.detail }}
>
> Evidence: {{ counts.tested }} tested · {{ counts.sourced }} sourced · {{ counts.uncertain }} uncertain. Generated {{ guide.meta.generated_at[:10] }} by {{ guide.meta.model }}.
{% if guide.prerequisites %}

## Before you start
{% for fact in guide.prerequisites %}
- {{ fact.text }} _[{{ fact.evidence }}{% if fact.source_urls %}: {{ fact.source_urls | join(", ") }}{% endif %}]_
{%- endfor %}
{% endif %}

## Steps
{% for step in guide.steps %}
{{ loop.index }}. **{{ step.title }}** ({{ ACTOR_LABELS[step.actor] }}, {{ step.time_estimate }})
{%- for action in step.actions %}
   - {{ action.text }}{% if action.url %} ({{ action.url }}){% endif %}
{%- endfor %}
{%- if step.note %}
   _Note:_ {{ step.note }}
{%- endif %}
{%- if step.agent_help %}
   _Agent:_ {{ step.agent_help }}
{%- endif %}
   _[{{ step.evidence }}{% if step.source_urls %}: {{ step.source_urls | join(", ") }}{% endif %}]_
{% endfor %}

## Approval

{{ guide.approval.summary }}

- **When needed:** {{ guide.approval.when_needed }}
- **Typical wait:** {{ guide.approval.typical_wait }}
{% for point in guide.approval.reviewers_check %}
- Reviewers check: {{ point }}
{%- endfor %}
{% if guide.blockers %}

## Blockers
{% for blocker in guide.blockers %}
- **{{ blocker.title }}:** {{ blocker.detail }} Way forward: {{ blocker.how_to_unblock }} _[{{ blocker.evidence }}]_
{%- endfor %}
{% endif %}
{% if guide.nuances %}

## Nuances
{% for fact in guide.nuances %}
- {{ fact.text }} _[{{ fact.evidence }}]_
{%- endfor %}
{% endif %}

## Agent vs. you

**Agent can:**
{% for point in guide.agent_split.agent_can %}
- {{ point }}
{%- endfor %}

**You must:**
{% for point in guide.agent_split.you_must %}
- {{ point }}
{%- endfor %}
{% if guide.open_questions %}

## Still uncertain
{% for question in guide.open_questions %}
- {{ question }}
{%- endfor %}
{% endif %}

## Sources
{% for source in guide.sources %}
- {{ source.title or source.url }}: {{ source.url }}
{%- endfor %}
