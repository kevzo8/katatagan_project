# Jira Import - Katatagan Week 1

## Files

- Import file: `KATATAGAN-JIRA-IMPORT-WEEK-01.csv`
- Human-readable source: `KATATAGAN-JIRA-TICKETS-WEEK-01.md`

## Recommended import method

Use **Jira Settings > System > External System Import > CSV**.

Why: the basic **Import work items from CSV** option does not preserve parent-child hierarchy. The External System Import does.

## Hierarchy

Jira only allows parent-child relationships that match its configured hierarchy. The safe hierarchy is:

**Epic > Feature (standard) > Sub-task**

A standard `Task` cannot be the child of a `Feature` because both are at the same hierarchy level. That is why the first import failed with `Given parent work item does not belong to appropriate hierarchy`.

The CSV imports the 12 Week 1 work items as **Sub-task** records under their features. If your space calls the child work type `Subtask` instead of `Sub-task`, map the `Sub-task` value to `Subtask` on the **Map values to work types** screen.

Before reimporting, delete the single work item created by the failed attempt so the epic is not duplicated.

## Field mapping

| CSV column | Jira field |
|---|---|
| Issue ID | Issue ID |
| Issue Key | Leave unmapped or blank |
| Summary | Summary |
| Issue Type | Issue Type |
| Status | Status |
| Priority | Priority |
| Labels | Labels |
| Parent | Parent |
| Output File | Optional custom field or label |
| Epic Name | Epic Name |
| Description | Description |
| User Story | Optional custom field |
| Functional Requirements | Optional custom field |
| Nonfunctional Requirements | Optional custom field |
| Implementation Approach | Optional custom field |
| Acceptance Criteria | Optional custom field |

## Notes

1. The CSV has 19 rows: 1 epic, 6 features, and 12 Week 1 subtasks.
2. Subtasks are grouped under their output Markdown file.
3. Keep the row order: epic first, then features, then subtasks.
4. `Issue ID` and `Parent` are numeric CSV reference IDs, not Jira issue keys. Do not replace them with `KAT-123` style keys.
5. `Issue Key` is blank because Jira will generate the keys on import. Leave it unmapped if the importer allows it.
6. If your project does not have a **Feature** issue type, map `Feature` to **Story** during import.
7. The full ticket content is already inside `Description` using Jira wiki markup. The separate requirement columns are optional; map them only if your project has matching custom fields.
8. `Output File` groups each subtask under the Markdown deliverable it supports. Map it to a custom field or label if useful, otherwise skip it.
9. Labels are space-separated in the CSV, as required by Jira.
10. The GFS comparison was an internal personal reference and is intentionally not included as a ticket.
11. Run **Validate** before starting the import.
12. The basic CSV importer will import the tickets as a flat list. Use External System Import if you need the epic > feature > subtask hierarchy.
