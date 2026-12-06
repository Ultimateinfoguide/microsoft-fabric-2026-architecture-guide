# Dataflow Gen1 to Gen2 migration checklist (CSV)

Use this independent planning kit to inventory Power BI Dataflow Gen1 dependencies before moving to Fabric Dataflow Gen2 (CI/CD). Browse everything here, or [download the original ZIP](../fabric-dataflow-migration-kit.zip).

- [Blank inventory CSV](inventory-template.csv): make a local copy before filling it in.
- [Completed fictional inventory CSV](example-inventory.csv): includes copy-first, in-place, and blocked examples.
- [Post-migration checklist](VALIDATION.md): verify the first refresh, data, and downstream consumers.
- [Offline Python checker](validate_inventory.py): checks the CSV for missing evidence; it does not access Fabric, change anything, or approve an upgrade.

## Worked example: Same dataflow ID, broken downstream refresh

**Fictional scenario:** Demo Region Lookup feeds a Power BI semantic model whose Power Query source still uses the legacy `PowerBI.Dataflows` connector. An in-place upgrade can preserve the dataflow ID, but the legacy connector cannot read Dataflow Gen2 (CI/CD). The report can still show its last imported data while its next model refresh fails. Checking that the report opens is not enough.

1. **Choose copy-first** if the Gen1 source must remain available. Use Save As to make a separate Gen2 item and leave production users on Gen1 while testing.
2. **Test a copy of the downstream model.** Repoint it using the supported Power Platform Dataflows connector where applicable. Confirm you selected the new dataflow and expected entity. Do not assume consumers follow the new ID automatically.
3. **Prove the cutover.** Complete a fresh Gen2 refresh and a downstream model refresh. Compare row counts, a known control total, and a report visual against the recorded baseline before switching production consumers. Do not retire Gen1 while checks are incomplete.

Use the [UIG migration wizard to choose copy-first or in-place](https://ultimateinfoguide.com/dataflow-gen1-to-gen2-upgrade-wizard/?utm_source=github&utm_medium=referral&utm_campaign=fabric_dataflow_migration&utm_content=browsable_readme). See [Microsoft’s upgrade documentation and connector instructions](https://learn.microsoft.com/en-us/fabric/data-factory/migrate-to-dataflow-gen2-using-upgrade-wizard#update-consumers-to-the-modern-power-platform-dataflows-connector).

## Run the offline check

```sh
python3 validate_inventory.py example-inventory.csv
```

The example intentionally exits with code 1: Demo Archive lacks migration evidence. A passing CSV does not validate a tenant or perform an upgrade. The example above is fictional, not a live Fabric test. Do not commit real inventory, workspace IDs, or secrets to a public repository.
