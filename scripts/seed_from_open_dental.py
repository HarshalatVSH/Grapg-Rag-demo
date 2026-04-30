"""Seed Neo4j from a live Open Dental instance.

Run this instead of seed_graph.py when you have Open Dental running.

Usage:
    python scripts/seed_from_open_dental.py
    python scripts/seed_from_open_dental.py --status S        # only Sent claims
    python scripts/seed_from_open_dental.py --status R        # only Received claims
    python scripts/seed_from_open_dental.py --since 2024-01-01
    python scripts/seed_from_open_dental.py --limit 200

OD ClaimStatus chars:
    U = Unsent   H = Hold   W = Waiting   S = Sent   R = Received   I = In Process
"""

import asyncio
import argparse
from datetime import datetime
from src.core.config import settings
from src.graph.connection import get_driver, close_driver
from src.graph.schema.constraints import apply_constraints
from src.graph.schema.indexes import apply_indexes
from src.graph import graph_builder
from src.ingestion.pms.pms_client import OpenDentalClient, OD_STATUS_MAP


async def main(claim_status: str | None, since: str | None, limit: int) -> None:
    if not settings.open_dental_developer_key.strip():
        print("ERROR: OPEN_DENTAL_DEVELOPER_KEY not set in .env")
        return

    print(f"Connecting to Open Dental at {settings.open_dental_base_url}")
    print(f"Auth: ODFHIR {settings.open_dental_developer_key[:6]}.../{settings.open_dental_customer_key[:6]}...")

    client = OpenDentalClient()
    driver = await get_driver()
    db = settings.neo4j_database

    try:
        # Test connection first
        print("\nTesting connection...")
        test = await client.get_claims(limit=1)
        print(f"Connected — Open Dental API responding")

        # Apply schema
        print("Applying Neo4j schema constraints and indexes...")
        await apply_constraints(driver, db)
        await apply_indexes(driver, db)

        # Fetch claims
        print(f"\nFetching claims (status={claim_status or 'all'}, limit={limit}, since={since or 'all'})...")
        raw_claims = await client.get_claims(
            claim_status=claim_status,
            sec_date_t_edit=f"{since} 00:00:00" if since else None,
            limit=limit,
        )
        print(f"Found {len(raw_claims)} claims from Open Dental")

        synced = skipped = 0
        errors = []

        for raw in raw_claims:
            claim_num = raw.get("ClaimNum")
            od_status = raw.get("ClaimStatus", "?")
            try:
                # Fetch procedure codes for this claim
                procs = []
                try:
                    procs = await client.get_claim_procedures(claim_num)
                except Exception:
                    pass
                ada_codes = [p.get("ProcCode", "") for p in procs if p.get("ProcCode")]

                claim = client.to_claim(raw, procedure_codes=ada_codes)
                await graph_builder.ingest_claim(driver, db, claim)

                ins_pay = float(raw.get("InsPayAmt", 0) or 0)
                print(f"  + {claim.claim_id:<12} status={od_status} → {claim.status:<12} "
                      f"codes={ada_codes or ['none']} fee=${raw.get('ClaimFee', 0):.2f} paid=${ins_pay:.2f}")
                synced += 1

            except Exception as exc:
                errors.append(f"ClaimNum {claim_num}: {exc}")
                print(f"  ! ClaimNum {claim_num}: {exc}")
                skipped += 1

        print(f"\nDone — synced {synced} claims, skipped {skipped}")
        if errors:
            print(f"\nErrors ({len(errors)}):")
            for e in errors:
                print(f"  {e}")

    except Exception as exc:
        print(f"\nFailed to connect to Open Dental: {exc}")
        print("\nMake sure:")
        print("  1. Open Dental is running on this machine (or on the network)")
        print("  2. The REST API is enabled: Setup → API → Enable REST API")
        print(f"  3. OPEN_DENTAL_BASE_URL={settings.open_dental_base_url} is correct")
        print(f"  4. Developer key '{settings.open_dental_developer_key}' is valid in OD")

    finally:
        await client.aclose()
        await close_driver()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed Neo4j from Open Dental")
    parser.add_argument("--status", help="OD ClaimStatus char: U H W S R I")
    parser.add_argument("--since", help="Only claims edited since this date (yyyy-mm-dd)")
    parser.add_argument("--limit", type=int, default=100, help="Max claims to fetch")
    args = parser.parse_args()
    asyncio.run(main(args.status, args.since, args.limit))
