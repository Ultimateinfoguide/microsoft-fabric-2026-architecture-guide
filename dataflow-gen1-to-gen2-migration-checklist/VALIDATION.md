# Post-migration validation

- Record the migration route and result per flow. For the wizard route, retain the upgrade report where permitted.
- Run the first Gen2 refresh. Confirm it completed and compare the output row count, a stable business-key sample, and relevant date ranges with your recorded baseline. A completed upgrade is not a completed refresh.
- Test downstream dataflows, semantic models, Excel workbooks, and other consumers under the identities that normally run them. Check connectors and bindings even if the wizard preserved the ID.
- Check changed schedules, incremental refresh, pipeline triggers, and integrations that called Gen1 APIs. Verify the first scheduled run and capture evidence.
- For a parallel copy, keep the original in place until the owner approves cutover. For in-place changes, use the documented continuity plan if validation fails; the original item is not restored automatically.
