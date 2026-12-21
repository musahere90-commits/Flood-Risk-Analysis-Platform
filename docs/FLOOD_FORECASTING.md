# FLOOD FORECASTING

Local forecasting remains blocked. An external issue requires the [feed fields](ENVIRONMENTAL_MONITORING.md) plus initialized, issued, expires, positive horizon_hours up to 720 from initialization to valid time, validated true, model, version, validation and uncertainty references, and inputs listing 1–32 reviewed observation IDs. Inputs must predate or equal initialization and be available by issue. Review model suitability and spatial and temporal compatibility independently before pinning. A validation reference alone cannot establish skill.

Supported targets are daily rainfall, level, discharge and inundated km². Valid time must follow issue time. Expiration must fall between valid time and 24 hours later. Past-valid or expired records cannot trigger new flags. Successful checks retain issues in the bounded ledger. Revisions require new identifiers. No probability interpretation, susceptibility conversion or locally fitted forecast.
