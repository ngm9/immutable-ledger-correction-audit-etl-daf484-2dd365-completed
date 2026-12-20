## Task Overview -- Testing out hte task token end to end

ClearLedger Risk is a platform that helps banks watch payments for fraud and compliance risk. One part of that platform loads vendor-supplied payment files into a ledger — a running record of money movements that compliance reviewers read to sign off on balances and to trace where every number came from. Each vendor file is treated as a single delivery, and that delivery is the boundary everything is organized around: a file arrives, its good rows are recorded, and a short summary of the load is saved so reviewers can connect any ledger entry back to the exact delivery that created it.

The project already starts up, reads the sample files, writes ledger rows, and saves a load summary, so at first glance it looks healthy. But reviewers have lost confidence in the results. Loading the same delivery twice changes the totals, a corrected payment seems to replace the original instead of being added alongside it in history, and the saved summary of a load sometimes disagrees with what is actually in the ledger. Until this is fixed, balances cannot be trusted and audit sign-off is blocked.

## Objectives

- Keep ledger facts consistent and immutable within each delivery boundary.
- Make every accepted entry traceable back to the delivery that produced it.
- Keep repeated processing of the same delivery reproducible without inflating results.
- What should the saved load summary guarantee before reviewers rely on it?

## Helpful Tips

- Compare what a file contains against what ends up recorded after one load and after a second identical load.
- Think about how a correction should relate to the entry it corrects when history must be preserved.
- Review where the boundary of a single delivery begins and ends across the moving parts of the pipeline.
- Analyze whether the recorded summary of a load can ever disagree with the rows that were actually committed.
- Explore how the work is grouped into transactions so partial results cannot leak through.

## How to Verify

- Run the provided pytest suite and confirm the invariant checks pass.
- Drive the pipeline through its YAML-configured entrypoint and inspect the ledger and the recorded load summary for agreement.
- Process the same delivery twice and confirm totals and recorded counts do not change on the second run.
- Confirm a corrected amount leaves earlier history intact and still traces back to its delivery.
