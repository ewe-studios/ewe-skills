# Separate feature outcomes from technical plans

## Outcome

Finish feature exploration and document the complete feature before any technical exploration.
Obtain explicit owner confirmation of the documented feature first.
This rule applies to code inspection, technical research, model design and implementation choices.
The owner approves separate plan directories for data models, databases and technical plans.
Keep features directly under the story’s `features/`. Create no feature subdirectories.
Use `01-feature` as an example. Replace it with the same numbered feature name throughout.
This change affects instructions, templates and checks. It has no user interface or screenshots.

## Templates

1. Keep the embedded `spec-by-example` template for `features/01-feature.md` inside each story.
2. Keep the title, context, scope, entities, verbs, laws, rules and scenarios in this file.
3. Add `templates/data_model.md` for `plans/data-models/01-feature.md`.
4. Add `templates/db.md` for `plans/db/01-feature.md` only when the feature uses a database.
5. Create a model file only when the feature uses models. Describe every model in that file. Include shared models that the feature uses.

Add `templates/feature-plan.md` for the story’s `plans/technicals/01-feature/core.md`.
Cover scope, outcomes, models, approved research, design, steps, tests, risks, rollback and owner approval.
Record the agreed technical direction and governing rules in the plan.
Connect each decision to an outcome, rationale and evidence.
Name responsibilities, dependencies, boundaries and prohibited choices. Resolve open decisions with the owner before writing the plan.

For each model, name its purpose, owner, identity and constraints.
List each field, meaning, type, required status, default and validation rule.
Show relationships and cardinality at both ends in a model diagram.
Use a state diagram to show states, triggers, conditions and transitions.
Explain when a model has no relationships or state changes.
Describe logical compatibility requirements. Keep technical details out of the feature.
Explain which of these concerns do not apply.

## Technical details in the plan directory

Put core technical design, decisions, rules, verification commands and code layout in `plans/technicals/01-feature/core.md`.
Keep acceptance metadata, executable examples and host mappings inside its `## Executable specification` section.
Use `mobile.md`, `desktop.md` and `web.md` inside `plans/technicals/01-feature/` for platform concerns and their tests when needed.
Preserve combined outcomes and executable evidence only in legacy features.
Keep logical models and diagrams in `plans/data-models/01-feature.md`.
Put physical storage decisions and queries in `plans/db/01-feature.md`.
Include serialization implementation, schema evolution, migrations and cross-feature storage connections there.
Keep domain requirements separate from physical definitions.

Confirm each storage model, engine, version and dialect with the owner before writing queries.
Explain why a model needs no persistent store when applicable.
Include complete data definition language (DDL) and data manipulation language (DML) statements, including reads.
Use native equivalents for document, graph and other stores.
Specify schema, constraints, indexes, migration order, transactions, parameters, errors and verification.
Map previous and current features to source paths, owners, keys, direction and cardinality.
Separate future proposals from executable changes. Add no speculative schema.
Test the relational example against a local database.

## Approval and locks

1. Explore and document the outcomes, laws and scenarios. Wait for explicit owner confirmation before any technical exploration.
2. Discuss each model decision with the owner. Record the decisions and reasons.
3. Obtain explicit owner approval for each applicable model and database plan before writing the technical plan.
4. Link each approved file from the technical plan. Omit inapplicable files and links.
5. Link the plan to its feature. Match the feature and main plan by filename.
6. Obtain explicit owner approval of the plan before implementation.
7. Check scenario parity. Lock `features/01-feature.md`, `plans/technicals/01-feature/core.md`, applicable model, database and platform plans, and associated acceptance tests together.
8. Repeat the affected approvals after an owner request changes the model or plan. Preserve existing locks until approved changes require replacement.

## Verification

1. Check for incomplete work and outdated examples first.
2. Test features with multiple models, with and without databases. Include a feature without models.
3. Check feature, story and workbench discovery with separate plans and legacy combined evidence together.
4. Confirm that checks count each feature once and ignore model, database and platform plan files during scenario discovery.
5. Confirm that missing scenarios fail in both layouts.
6. Verify that the lock detects changes to each protected file. Keep existing flat files and locks intact.
