"""Mide las 13 colecciones Lippi sin solaparse con una pasada de ingesta."""
from __future__ import annotations

import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path

import asyncpg
from dotenv import dotenv_values

from scrapers.base import CategoryRef
from scrapers.http import FetchError, HttpClient
from scrapers.stores.shopify_family import LippiAdapter, parse_listing


KEYS = (
    "botas-mujer", "botines-hombre", "botines-mujer", "botines-ninos",
    "cortavientos-kids", "impermeables-ninos", "insulados-ninos",
    "sandalias-hombre", "sandalias-mujer", "sandalias-ninos",
    "zapatillas-ninos", "zapatos", "zapatos-ninos",
)
CHECKPOINT = Path(__file__).with_name("lippi_13_probe_result.json")
PASS_START = datetime(2026, 11, 11, 16, 56, tzinfo=timezone.utc)
PASS_END = datetime(2026, 11, 12, 5, 0, tzinfo=timezone.utc)


async def main() -> None:
    dsn = dotenv_values(Path.home() / "servicios/ofertoon/.env")["DATABASE_URL"]
    dsn = dsn.replace("@postgres:5432", "@localhost:5436")
    conn = await asyncpg.connect(dsn)
    try:
        running = await conn.fetchval(
            "SELECT count(*) FROM scrape_runs WHERE status='running'"
        )
        if running:
            raise RuntimeError("hay una pasada activa; no sondear Lippi")
        rows = await conn.fetch(
            "SELECT c.slug AS category, sc.store_key FROM store_categories sc "
            "JOIN stores s ON s.id=sc.store_id "
            "JOIN categories c ON c.id=sc.category_id "
            "WHERE s.slug='lippi' AND sc.store_key=ANY($1::text[]) "
            "AND sc.is_active ORDER BY c.slug, sc.store_key",
            list(KEYS),
        )
        if len(rows) != len(KEYS):
            raise RuntimeError(f"esperaba 13 llaves activas, llegaron {len(rows)}")
        results = json.loads(CHECKPOINT.read_text()) if CHECKPOINT.exists() else {}
        async with HttpClient(timeout=30, max_retries=0) as http:
            for row in rows:
                key, slug = row["store_key"], row["category"]
                if key in results:
                    continue
                category = CategoryRef(slug=slug, store_key=key)
                raw_count = 0
                parsed = []
                page_sizes = []
                try:
                    for page in range(1, 5):
                        url = (
                            f"{LippiAdapter.base_url}/collections/{key}"
                            f"/products.json?limit=250&page={page}"
                        )
                        payload = json.loads(await http.get_text(url, rps=0.1))
                        source = payload.get("products")
                        if not isinstance(source, list):
                            raise RuntimeError(f"sin products[] en {url}")
                        page_sizes.append(len(source))
                        raw_count += len(source)
                        parsed.extend(parse_listing(
                            payload, store_slug="lippi",
                            base_url=LippiAdapter.base_url, category=category,
                            scraped_at=datetime.now(timezone.utc),
                            emitir_por_producto=True,
                        ))
                        if len(source) < 250:
                            break
                    else:
                        raise RuntimeError(f"{key}: cuatro páginas llenas")
                except FetchError as exc:
                    print(f"{key}: HTTP {exc.status_code}, se detiene la sonda", flush=True)
                    break
                ids = sorted({p.store_sku for p in parsed})
                empty_collection_status = None
                if raw_count == 0:
                    try:
                        raw_collection = await http.get_text(
                            f"{LippiAdapter.base_url}/collections/{key}.json",
                            rps=0.1,
                        )
                        empty_collection_status = (
                            "collection_json" if json.loads(raw_collection).get("collection")
                            else "json_without_collection"
                        )
                    except FetchError as exc:
                        empty_collection_status = f"HTTP {exc.status_code}"
                db_rows = await conn.fetch(
                    "SELECT l.store_sku, c.slug AS category, "
                    "EXISTS (SELECT 1 FROM price_points pp WHERE pp.listing_id=l.id "
                    "AND pp.observed_at >= $2 AND pp.observed_at < $3) AS nov11 "
                    "FROM listings l JOIN stores s ON s.id=l.store_id "
                    "JOIN categories c ON c.id=l.category_id "
                    "WHERE s.slug='lippi' AND l.store_sku=ANY($1::text[])",
                    ids, PASS_START, PASS_END,
                )
                result = {
                    "key": key, "category": slug, "page_sizes": page_sizes,
                    "source_products": raw_count, "valid_products": len(ids),
                    "in_db": len(db_rows),
                    "same_category": sum(r["category"] == slug for r in db_rows),
                    "observed_nov11_pass": sum(r["nov11"] for r in db_rows),
                    "missing_ids": sorted(set(ids) - {r["store_sku"] for r in db_rows}),
                    "empty_collection_status": empty_collection_status,
                    "checked_at_utc": datetime.now(timezone.utc).isoformat(),
                }
                results[key] = result
                CHECKPOINT.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n")
                print(json.dumps(result, ensure_ascii=False), flush=True)
        print(f"completadas {len(results)}/{len(KEYS)}", flush=True)
    finally:
        await conn.close()


asyncio.run(main())
