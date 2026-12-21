# FLOODSCOPE AI ASSISTANT

Use the Command Center question box. Try “What rainfall is available?” then “Source?” or “Which districts appear in historical evidence?” The local assistant retrieves topic-specific findings with references and limitations. It retains only the prior topic in the current view. No text is sent to third-party AI services. It cannot answer arbitrary location, date or causal questions. Always read the returned area and period. Questions about live conditions are refused. Inputs are limited to 300 characters.

## Release verification

POST /api/v1/monitor/assistant accepts question and optional context. The Command Center passes the previous topic. Answers use the default local snapshot regardless of the rainfall form selection. Read the displayed date where supplied. Keyword matching cannot reliably interpret every phrasing or compound question.

Local HTTP checks covered terrain, training, real-time rain, forecasts, alerts, gauges, history, reports, an unsupported topic and a rainfall source follow-up. Terrain identified the missing DEM and river inputs. Training reported no active model. The forecast response reported zero eligible issues. The three flags were local research records.

After correcting accidental rainfall matches inside unrelated words, 13 monitoring tests passed with one GDAL configuration warning and 45 Node tests passed. The full Python suite was not rerun for this change. Browser presentation remains unverified.
