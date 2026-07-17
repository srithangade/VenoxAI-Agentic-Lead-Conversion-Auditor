# Lead Conversion Audit: Cedar Table Test Kitchen

- Run ID: `multi-52a0019d-9477-4f7b-9f5f-bffae1e849c1`
- Industry: Restaurant
- Provider: mock-rules-v1
- Mock-generated: yes
- Human-review status: **Pending review**
- External actions performed: **false**

## Validated findings

### F001: Appointment booking

- Issue: The appointment flow requires an offline or staff-mediated step.
- Evidence: E001
- Recommendation: Test a self-service booking option while retaining the current assisted channel.
- Metric: Booking completion rate
- Severity / confidence: high / 0.87
- Critic decision: approved — The finding is evidence-linked, specific, measurable, and avoids causal claims.

### F002: Follow-up process

- Issue: Follow-up is inconsistent or not tracked as a repeatable process.
- Evidence: E006
- Recommendation: Define a documented follow-up cadence with an owner, due date, and outcome status.
- Metric: Percentage of new leads followed up within the target window
- Severity / confidence: high / 0.87
- Critic decision: approved — The finding is evidence-linked, specific, measurable, and avoids causal claims.

### F003: Response-time process

- Issue: The stated response process may leave high-intent inquiries waiting.
- Evidence: E007
- Recommendation: Set a measurable response-time target and assign backup coverage for unanswered inquiries.
- Metric: Median first-response time
- Severity / confidence: high / 0.87
- Critic decision: approved — The finding is evidence-linked, specific, measurable, and avoids causal claims.

## Evidence

- **E001** (website_text, Appointment booking): “Online booking is not available.”
  - Observation: The supplied website_text explicitly states this appointment booking detail. (confidence 0.98)
- **E002** (website_text, Response-time process): “Reserve a table by calling us during service hours.”
  - Observation: The supplied website_text explicitly states this response-time process detail. (confidence 0.98)
- **E003** (website_text, Trust signal): “Reviews from diners are displayed beside the menu.”
  - Observation: The supplied website_text explicitly states this trust signal detail. (confidence 0.98)
- **E004** (website_text, Call-to-action): “Contact us to learn more about private events.”
  - Observation: The supplied website_text explicitly states this call-to-action detail. (confidence 0.98)
- **E005** (crm_notes, Appointment booking): “Reservations are written in a shared spreadsheet.”
  - Observation: The supplied crm_notes explicitly states this appointment booking detail. (confidence 0.98)
- **E006** (crm_notes, Follow-up process): “Follow-up is not tracked after a private-event inquiry.”
  - Observation: The supplied crm_notes explicitly states this follow-up process detail. (confidence 0.98)
- **E007** (lead_process_notes, Response-time process): “Missed calls go to voicemail.”
  - Observation: The supplied lead_process_notes explicitly states this response-time process detail. (confidence 0.98)
- **E008** (lead_process_notes, Appointment booking): “Staff sometimes return reservation calls within 48 hours.”
  - Observation: The supplied lead_process_notes explicitly states this appointment booking detail. (confidence 0.98)
- **E009** (lead_process_notes, Appointment booking): “No confirmation message is sent after a phone reservation.”
  - Observation: The supplied lead_process_notes explicitly states this appointment booking detail. (confidence 0.98)

## Review notice

This synthetic decision-support output is not published or acted upon automatically. A human must approve, reject, or request revision.
