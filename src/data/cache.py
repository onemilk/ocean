import sqlite3
import time
from pathlib import Path
from typing import Optional, Union

import pandas as pd
import xarray as xr


class CacheManager:
    def __init__(self, cache_dir: Path):
        self._cache_dir = Path(cache_dir)
        self._cache_dir.mkdir(parents=True, exist_ok=True)
        self._db_path = self._cache_dir / "cache.db"
        self._netcdf_dir = self._cache_dir / "netcdf"
        self._netcdf_dir.mkdir(exist_ok=True)
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(str(self._db_path)) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS cache_meta (
                    key TEXT PRIMARY KEY,
                    storage_type TEXT NOT NULL,
                    file_path TEXT,
                    created_at REAL NOT NULL,
                    ttl_hours REAL
                )
            """)

    def put(
        self,
        key: str,
        data: Union[pd.DataFrame, xr.DataArray, xr.Dataset],
        ttl_hours: float = 24.0,
    ) -> None:
        now = time.time()
        if isinstance(data, (xr.DataArray, xr.Dataset)):
            file_path = self._netcdf_dir / f"{key}.nc"
            data.to_netcdf(file_path)
            if isinstance(data, xr.DataArray):
                storage_type = "netcdf_dataarray"
            else:
                storage_type = "netcdf_dataset"
        elif isinstance(data, pd.DataFrame):
            file_path = self._cache_dir / f"{key}.parquet"
            data.to_parquet(file_path)
            storage_type = "parquet"
        else:
            raise TypeError(f"Unsupported data type: {type(data)}")

        with sqlite3.connect(str(self._db_path)) as conn:
            conn.execute(
                """INSERT OR REPLACE INTO cache_meta (key, storage_type, file_path, created_at, ttl_hours)
                   VALUES (?, ?, ?, ?, ?)""",
                (key, storage_type, str(file_path), now, ttl_hours),
            )

    def get(self, key: str) -> Optional[Union[pd.DataFrame, xr.DataArray, xr.Dataset]]:
        with sqlite3.connect(str(self._db_path)) as conn:
            row = conn.execute(
                "SELECT storage_type, file_path, created_at, ttl_hours FROM cache_meta WHERE key = ?",
                (key,),
            ).fetchone()

        if row is None:
            return None

        storage_type, file_path, created_at, ttl_hours = row
        if ttl_hours is not None and (time.time() - created_at) > ttl_hours * 3600:
            return None

        path = Path(file_path)
        if not path.exists():
            return None

        if storage_type == "netcdf_dataarray":
            return xr.open_dataarray(path)
        elif storage_type == "netcdf_dataset":
            return xr.open_dataset(path)
        elif storage_type == "parquet":
            return pd.read_parquet(path)
        return None

    def cleanup(self) -> int:
        removed = 0
        now = time.time()
        with sqlite3.connect(str(self._db_path)) as conn:
            rows = conn.execute(
                "SELECT key, file_path, created_at, ttl_hours FROM cache_meta"
            ).fetchall()
            for key, file_path, created_at, ttl_hours in rows:
                is_expired = ttl_hours is not None and (now - created_at) > ttl_hours * 3600
                file_missing = not Path(file_path).exists()
                if is_expired or file_missing:
                    if not file_missing:
                        Path(file_path).unlink(missing_ok=True)
                    conn.execute("DELETE FROM cache_meta WHERE key = ?", (key,))
                    removed += 1
        return removed

    def disk_usage_mb(self) -> float:
        total = 0
        for f in self._cache_dir.rglob("*"):
            if f.is_file():
                total += f.stat().st_size
        return total / (1024 * 1024)