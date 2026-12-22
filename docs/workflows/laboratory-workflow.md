# Laboratory Workflow

1. **Order** – A doctor (during consultation) or an authorized lab user creates
   an order with one or more catalogue tests. Prices are copied server-side.
2. **Sample collection** – Lab staff collect the sample; a per-tenant sample
   number is generated and the order item becomes `sample_collected`. The order
   moves to `in_progress`.
3. **Result entry** – A user with `laboratory.results.enter` records the value,
   unit, reference range and interpretation. The result is
   `pending_verification`; the order item becomes `result_entered`.
4. **Verification** – A different authorized user with
   `laboratory.results.verify` verifies the result. Verification stamps the
   user and time and marks the item verified; when all items are verified the
   order completes.
5. **Report** – A ReportLab PDF is rendered from persisted results with patient,
   test, result, range, verifier and order details.
6. **Release** – Only verified results can be released to the patient portal.
7. **Amendment** – Correcting a result writes a `lab_result_amendments` row with
   the previous value, new value, reason and actor. A verified result returns to
   `pending_verification` and must be verified again.

Access rules: staff need the relevant lab permissions; doctors may read
authorized results; portal patients only see verified and released results.
