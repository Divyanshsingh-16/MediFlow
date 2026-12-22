# IPD Workflow

## Admission

1. Authorized staff choose branch, patient, attending doctor and an available
   bed, with admission reason and expected discharge date.
2. The admission number (`ADM-…`) is generated.
3. The bed row is locked (`SELECT … FOR UPDATE`) and checked for an existing
   active allocation.
4. A `bed_allocations` row is created and the bed becomes `occupied` in the same
   transaction.
5. A partial unique index on `bed_allocations(bed_id) WHERE released_at IS NULL`
   is the final database-level guard against double allocation.

## Inpatient care

- Nursing staff add timestamped nursing notes.
- Medication administration records link to prescription items when available.
- Bed transfer locks the new bed, creates a new active allocation, marks the old
  allocation `transferred` with a release time, and frees the old bed.

## Discharge

1. Staff prepare the discharge summary (diagnosis, treatment, medications,
   follow-up).
2. Saving without `finalize` keeps the patient admitted.
3. Finalizing sets `finalized_at`/approver, releases the active bed allocation,
   marks the bed available, and closes the admission with an actual discharge
   timestamp.
4. Final billing is handled through the billing module (an invoice can reference
   the admission).
5. The discharge summary and admission stay available for the patient record and
   portal documents.

All allocation, transfer and discharge operations are transactional; any
failure rolls back the entire operation.
