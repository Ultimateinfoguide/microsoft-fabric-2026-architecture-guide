# fabric-cicd 1.5.0: Semantic model binding failed

A read-only preflight for Microsoft Fabric deployments: distinguish an incorrect connection ID from a valid connection listed after page one. It does not publish, bind, refresh, or delete anything.

## Run the example offline

Download and unzip [the preflight kit](./semantic-model-binding-preflight.zip). In its extracted folder, use Python 3.10+ and install the dependency in a virtual environment.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python preflight.py --parameter parameter.before.yml --environment TEST --model Orders --fixture fixtures/connections.json
python preflight.py --parameter parameter.after.yml --environment TEST --model Orders --fixture fixtures/connections.json
python preflight.py --parameter parameter.later-page.yml --environment TEST --model Orders --fixture fixtures/connections.json
```

| Fixture | Expected result | Exit |
| --- | --- | --- |
| Wrong or invisible ID | NOT_VISIBLE | 2 |
| Intended ID visible on page one | PAGE_ONE_VISIBLE | 0 |
| ID first appears on a later page | LATER_PAGE_BLOCK | 2 |

These are synthetic cases, not Fabric deployment logs. All 15 local unit tests passed. A pass confirms visibility only, not binding permissions, the intended data source, or a successful refresh. The optional live GET mode in the archive was not tested against a tenant.

## Before rerunning

When strict binding fails, earlier writes can remain. Inspect the target and the deployment logs before retrying. See [Microsoft’s v1.5.0 binding notes](https://microsoft.github.io/fabric-cicd/1.5.0/how_to/parameterization/#binding-failures) for first-page lookup and failure behavior, or the [UIG Fabric CI/CD setup tutorial](https://ultimateinfoguide.com/microsoft-fabric-cicd-tutorial/?utm_source=github&utm_medium=referral&utm_campaign=fabric_cicd_binding&utm_content=setup_tutorial) for the broader deployment workflow.


[Read UIG’s semantic model binding recovery guide](https://ultimateinfoguide.com/fabric-cicd-semantic-model-binding-failed/?utm_source=github&utm_medium=referral&utm_campaign=fabric_cicd_binding&utm_content=companion_readme) to see what may already be deployed and what to check before rerunning.
