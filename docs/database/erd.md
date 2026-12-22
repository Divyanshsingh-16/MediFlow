# Entity Relationship Diagram

MediFlow uses a shared PostgreSQL schema with a `tenant_id` column on every
tenant-owned table. The complete column-level catalog is in
[data-dictionary.md](./data-dictionary.md); this page shows the domain
relationships.

## 1. Tenancy, identity and RBAC

```mermaid
erDiagram
    ORGANIZATIONS ||--o{ BRANCHES : operates
    ORGANIZATIONS ||--o{ ORGANIZATION_MODULES : enables
    ORGANIZATIONS ||--o{ SUBSCRIPTIONS : holds
    SUBSCRIPTION_PLANS ||--o{ SUBSCRIPTIONS : governs
    ORGANIZATIONS ||--o{ MEMBERSHIPS : has
    BRANCHES ||--o{ MEMBERSHIPS : scopes
    USERS ||--o{ MEMBERSHIPS : joins
    USERS ||--o{ REFRESH_TOKENS : owns
    USERS ||--o{ PASSWORD_RESET_TOKENS : requests
    MEMBERSHIPS ||--o{ MEMBERSHIP_ROLES : assigned
    ROLES ||--o{ MEMBERSHIP_ROLES : grants
    ROLES ||--o{ ROLE_PERMISSIONS : includes
    PERMISSIONS ||--o{ ROLE_PERMISSIONS : granted

    ORGANIZATIONS {
        uuid id PK
        string name
        string slug UK
        string organization_type
        string timezone
        string currency
        string status
    }
    BRANCHES {
        uuid id PK
        uuid tenant_id FK
        string branch_code
        bool is_active
    }
    USERS {
        uuid id PK
        string email UK
        string password_hash
        bool is_platform_admin
    }
    MEMBERSHIPS {
        uuid id PK
        uuid tenant_id FK
        uuid user_id FK
        uuid branch_id FK
        bool is_active
    }
    ROLES {
        uuid id PK
        uuid tenant_id FK
        string name
    }
    PERMISSIONS {
        uuid id PK
        string key UK
    }
```

## 2. Patients, appointments, OPD and EMR

```mermaid
erDiagram
    ORGANIZATIONS ||--o{ PATIENTS : owns
    PATIENTS ||--o{ PATIENT_CONTACTS : has
    PATIENTS ||--o{ PATIENT_ALLERGIES : has
    PATIENTS ||--o{ PATIENT_DOCUMENTS : has
    PATIENTS ||--o{ PATIENT_CONSENTS : gives
    PATIENTS ||--o{ PATIENT_IDENTIFIERS : identified_by
    PATIENTS ||--o{ APPOINTMENTS : books
    DOCTORS ||--o{ APPOINTMENTS : sees
    APPOINTMENTS ||--o| ENCOUNTERS : opens
    PATIENTS ||--o{ ENCOUNTERS : attends
    DOCTORS ||--o{ ENCOUNTERS : conducts
    ENCOUNTERS ||--o{ VITALS : records
    ENCOUNTERS ||--o{ DIAGNOSES : has
    ENCOUNTERS ||--o{ CLINICAL_NOTES : documents
    CLINICAL_NOTES ||--o{ CLINICAL_NOTE_VERSIONS : versions
    ENCOUNTERS ||--o{ PRESCRIPTIONS : issues
    PRESCRIPTIONS ||--o{ PRESCRIPTION_ITEMS : contains
    APPOINTMENTS ||--o| OPD_TOKENS : queues
    OPD_TOKENS ||--o{ WAITING_QUEUE_EVENTS : logs
    USERS ||--o| DOCTORS : profile
    USERS ||--o| STAFF : profile
    DEPARTMENTS ||--o{ DOCTORS : groups
    DOCTORS ||--o{ DOCTOR_SCHEDULES : available

    PATIENTS {
        uuid id PK
        uuid tenant_id FK
        string patient_number
        string first_name
        string last_name
        date date_of_birth
        string phone
        string status
    }
    APPOINTMENTS {
        uuid id PK
        uuid tenant_id FK
        uuid patient_id FK
        uuid doctor_id FK
        date appointment_date
        time start_time
        time end_time
        string status
    }
    ENCOUNTERS {
        uuid id PK
        uuid tenant_id FK
        uuid patient_id FK
        uuid doctor_id FK
        uuid appointment_id FK
        string status
    }
    PRESCRIPTIONS {
        uuid id PK
        uuid tenant_id FK
        uuid patient_id FK
        uuid encounter_id FK
        uuid doctor_id FK
        string status
        bool released_to_patient
    }
```

## 3. Billing

```mermaid
erDiagram
    PATIENTS ||--o{ INVOICES : billed
    ENCOUNTERS ||--o{ INVOICES : generates
    ADMISSIONS ||--o{ INVOICES : final_bill
    INVOICES ||--o{ INVOICE_ITEMS : contains
    INVOICES ||--o{ PAYMENTS : receives
    PAYMENTS ||--o{ REFUNDS : refunded

    INVOICES {
        uuid id PK
        uuid tenant_id FK
        uuid patient_id FK
        string invoice_number UK
        numeric total_amount
        numeric paid_amount
        numeric balance_amount
        string status
    }
    PAYMENTS {
        uuid id PK
        uuid tenant_id FK
        uuid invoice_id FK
        string receipt_number UK
        numeric amount
        string payment_method
        string status
    }
    REFUNDS {
        uuid id PK
        uuid tenant_id FK
        uuid payment_id FK
        numeric amount
        string status
    }
```

## 4. Pharmacy

```mermaid
erDiagram
    MEDICINE_CATEGORIES ||--o{ MEDICINES : classifies
    SUPPLIERS ||--o{ MEDICINE_BATCHES : supplies
    MEDICINES ||--o{ MEDICINE_BATCHES : stocked_as
    SUPPLIERS ||--o{ PHARMACY_PURCHASES : sells_to
    PHARMACY_PURCHASES ||--o{ PHARMACY_PURCHASE_ITEMS : contains
    MEDICINES ||--o{ PHARMACY_PURCHASE_ITEMS : purchased
    MEDICINE_BATCHES ||--o{ PHARMACY_PURCHASE_ITEMS : received_as
    PHARMACY_SALES ||--o{ PHARMACY_SALE_ITEMS : contains
    MEDICINE_BATCHES ||--o{ PHARMACY_SALE_ITEMS : sold_from
    MEDICINES ||--o{ PHARMACY_SALE_ITEMS : sold_as
    PRESCRIPTIONS ||--o{ PHARMACY_SALES : dispensed_by
    MEDICINE_BATCHES ||--o{ STOCK_TRANSACTIONS : ledger

    MEDICINES {
        uuid id PK
        uuid tenant_id FK
        string medicine_code
        string name
        int reorder_level
    }
    MEDICINE_BATCHES {
        uuid id PK
        uuid tenant_id FK
        uuid medicine_id FK
        string batch_number
        date expiry_date
        int quantity_received
        int quantity_available
    }
    STOCK_TRANSACTIONS {
        uuid id PK
        uuid tenant_id FK
        uuid batch_id FK
        string transaction_type
        int quantity
        string reference_type
        uuid reference_id
    }
```

## 5. Laboratory

```mermaid
erDiagram
    PATIENTS ||--o{ LAB_ORDERS : tests
    ENCOUNTERS ||--o{ LAB_ORDERS : requests
    DOCTORS ||--o{ LAB_ORDERS : orders
    LAB_ORDERS ||--o{ LAB_ORDER_ITEMS : contains
    LAB_TESTS ||--o{ LAB_ORDER_ITEMS : requested
    LAB_ORDER_ITEMS ||--o{ LAB_SAMPLES : sampled
    LAB_ORDER_ITEMS ||--o{ LAB_RESULTS : results
    LAB_RESULTS ||--o{ LAB_RESULT_AMENDMENTS : amended
    LAB_RESULTS ||--o{ LAB_RESULT_FILES : attaches

    LAB_ORDERS {
        uuid id PK
        uuid tenant_id FK
        uuid patient_id FK
        uuid encounter_id FK
        string order_number UK
        string priority
        string status
    }
    LAB_ORDER_ITEMS {
        uuid id PK
        uuid tenant_id FK
        uuid order_id FK
        uuid lab_test_id FK
        string status
        numeric price
    }
    LAB_RESULTS {
        uuid id PK
        uuid tenant_id FK
        uuid order_item_id FK
        text result_value
        string status
        uuid verified_by FK
        bool released_to_patient
    }
```

## 6. IPD, beds and nursing

```mermaid
erDiagram
    BRANCHES ||--o{ WARDS : contains
    WARDS ||--o{ ROOMS : contains
    ROOMS ||--o{ BEDS : contains
    PATIENTS ||--o{ ADMISSIONS : admitted
    DOCTORS ||--o{ ADMISSIONS : attends
    ADMISSIONS ||--o{ BED_ALLOCATIONS : occupies
    BEDS ||--o{ BED_ALLOCATIONS : assigned
    ADMISSIONS ||--o{ NURSING_NOTES : observed
    ADMISSIONS ||--o{ MEDICATION_ADMINISTRATIONS : medicated
    ADMISSIONS ||--o| DISCHARGE_SUMMARIES : closed_by
    PRESCRIPTION_ITEMS ||--o{ MEDICATION_ADMINISTRATIONS : administered

    ADMISSIONS {
        uuid id PK
        uuid tenant_id FK
        uuid patient_id FK
        uuid attending_doctor_id FK
        string admission_number UK
        datetime admission_date
        string status
    }
    BED_ALLOCATIONS {
        uuid id PK
        uuid tenant_id FK
        uuid admission_id FK
        uuid bed_id FK
        datetime allocated_at
        datetime released_at
    }
    BEDS {
        uuid id PK
        uuid tenant_id FK
        uuid room_id FK
        string bed_number
        string status
    }
    DISCHARGE_SUMMARIES {
        uuid id PK
        uuid tenant_id FK
        uuid admission_id FK
        datetime finalized_at
    }
```

A partial unique index (`uq_bed_allocations_active_bed`) guarantees that at
most one active allocation exists per bed, and bed allocation is also performed
under a `SELECT ... FOR UPDATE` row lock.

## 7. Patient portal, notifications and audit

```mermaid
erDiagram
    PATIENTS ||--o| PATIENT_PORTAL_ACCOUNTS : accesses
    USERS ||--o| PATIENT_PORTAL_ACCOUNTS : logs_in
    PATIENTS ||--o{ PATIENT_CORRECTION_REQUESTS : requests
    USERS ||--o{ NOTIFICATIONS : receives
    ORGANIZATIONS ||--o{ NOTIFICATIONS : scopes
    ORGANIZATIONS ||--o{ AUDIT_LOGS : records
    USERS ||--o{ AUDIT_LOGS : acts

    PATIENT_PORTAL_ACCOUNTS {
        uuid id PK
        uuid tenant_id FK
        uuid patient_id FK
        uuid user_id FK
        string status
    }
    AUDIT_LOGS {
        uuid id PK
        uuid tenant_id FK
        uuid actor_user_id FK
        string action
        string resource_type
        string resource_id
        json metadata_json
    }
```
