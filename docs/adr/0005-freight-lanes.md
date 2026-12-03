# 0005 Freight is a rate a kilo per lane

Status: Accepted, GP, 1 and 2 Dec 2026 (part F1). Code: `rules/freight.py`, Prices > Freight rates.

**Decision.** Prices paid include freight and exclude GST, so a price paid is set against should-cost plus freight. Freight
is rupees a kilo for a lane (mill factory, by SAP supplier code and location, to the receiving plant), dated: a line takes
the rate in force on its order date; a line before a lane's first rate takes that first rate. Lookup order: code +
location + plant, code + plant, mill group + plant, else "Freight not set". A rate is never overwritten; a new one is added
with the day it holds from.

**Consequences.** Rates, supplier locations and template uploads are recorded in the change record (part F0). A rate must
not be negative (database rule `f0_freight_rate_not_negative`).
