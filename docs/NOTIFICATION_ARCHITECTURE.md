# NOTIFICATION ARCHITECTURE

Set notifications to true in FLOOD_MONITOR_CONFIG to opt into the local inbox for new flags. Inbox events share the flag identifier. Creation and deduplication are committed together with the alert. If writing fails, retry the check after correcting storage problems. Acknowledging or resolving marks the corresponding item read. No network delivery, external notification retries, email or webhook integration. Additional delivery channels require explicit authorization, secret handling and independent delivery tracking.
