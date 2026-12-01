# NavIC-Only Positioning Setup (`NAVIC_ONLY`)

Official ISRO Reference: https://www.isro.gov.in/ISRO_EN/SatelliteNavigationServices.html

## Strict Policy
RESQ-AI enforces `POSITIONING_SYSTEM=NAVIC_ONLY`:
- **Prohibited sources:** US GPS (`$GP*`), GLONASS (`$GL*`), Galileo (`$GA*`), BeiDou (`$BD*` / `$GB*`), QZSS (`$GQ*`), unverified multi-constellation (`$GN*`), browser `navigator.geolocation`, smartphone fused GPS, and synthetic GPS coordinates.
- **No silent fallback:** When NavIC hardware is unavailable, the system displays `NAVIC RECEIVER NOT CONNECTED` and keeps detection coordinates `null`.

## Configuration (`.env`)
```env
POSITIONING_SYSTEM=NAVIC_ONLY
NAVIC_ENABLED=true
GPS_ENABLED=false
MULTI_CONSTELLATION_ENABLED=false
NAVIC_INPUT_MODE=serial
NAVIC_SERIAL_PORT=COM3
NAVIC_BAUD_RATE=9600
NAVIC_MAX_POSITION_AGE_SECONDS=5
```

## Supported Protocols & Validation
- **NMEA 0183:** Accepts NavIC/IRNSS talker sentences (`$GIGGA`, `$GIRMC`, `$GIGSA`, `$GIGSV`); explicitly rejects `$GP*`, `$GL*`, `$GA*`, `$BD*`, `$GB*`, `$GQ*`, and `$GN*` unless receiver configuration verifies NavIC-only solution.
- **RINEX v3/v4:** Accepts `I` (IRNSS/NavIC) system headers; rejects `G`, `R`, `E`, `C`, and mixed `M`.
- **JSON / CSV / RTCM metadata:** Requires `constellation_source` in `NAVIC`, `NAVIC_ONLY`, `IRNSS`, `GI`, `NAVIC_L5`, `NAVIC_S`, or `NAVIC_L1`.
- **Staleness & Bounds:** Rejects `(0, 0)`, out-of-range lat/lon, invalid fix statuses, and live observations older than `NAVIC_MAX_POSITION_AGE_SECONDS`.

## Historical Demonstration Mode
Recorded NavIC sample logs can be ingested with `is_historical_sample=true`. They are stored and rendered explicitly as `historical_demo_navic` (`NAVIC_HISTORICAL_DEMO`), never as live positioning.

## Limitations
- Standalone NavIC positioning accuracy differs from SBAS/RTK-corrected positioning; target `< 10 m` mean georeferencing error requires independent Ground Control Point (GCP) validation via `/api/georeference`.
- Hardware receiver integration requires testing with a physical NavIC-capable module (e.g., Accord / NTL / u-blox/NavIC L5/L1 receiver) on the target host.
