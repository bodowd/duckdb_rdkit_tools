import logging
import argparse
import os
import time
import chembl_downloader
import duckdb

logger = logging.getLogger("[copy chembl to duckdb]")


def download_chembl(chembl_version: str) -> None:
    t1 = time.time()
    logger.info(
        f"Downloading and extracting chembl {chembl_version} sqlite database..."
    )
    chembl_downloader.download_extract_sqlite(version=chembl_version)
    t2 = time.time()
    logger.info(f"Done, took {t2 - t1} sec")


def copy_chembl_to_duckdb(chembl_version: str, duckdb_path: str) -> None:
    chembl_path = download_chembl(chembl_version)
    logger.info("=" * 40)

    t1 = time.time()
    chembl_path = os.path.expanduser(
        os.path.join(
            "~", ".data", "chembl", chembl_version, f"chembl_{chembl_version}.db"
        )
    )

    logger.info("Copying chembl from sqlite to duckdb...")
    con = duckdb.connect(duckdb_path)
    con.execute("INSTALL sqlite;")
    con.execute("LOAD sqlite;")
    con.execute(f"ATTACH '{chembl_path}' AS chembl (TYPE sqlite);")

    all_tables_tuple = con.execute(
        "SELECT table_name FROM information_schema.tables WHERE table_catalog = 'chembl';"
    ).fetchall()

    all_tables = [i[0] for i in all_tables_tuple]
    logger.info(f"{len(all_tables)} tables to copy from sqlite to duckdb")
    for n, tbl in enumerate(all_tables):
        tstart = time.time()
        con.execute(f"CREATE TABLE IF NOT EXISTS {tbl} AS SELECT * FROM chembl.{tbl};")
        logger.info(
            f"Copied {tbl} in {time.time() - tstart} sec, {len(all_tables) - n} tables left to copy"
        )

    con.execute("DETACH chembl;")
    logger.info(
        f"Copied chembl {chembl_version} from sqlite to duckdb in {time.time() - t1} sec"
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    parser = argparse.ArgumentParser(
        description="Download the chembl database and copy it into duckdb"
    )

    parser.add_argument("--version", required=True, help="ChemBL version (default: 35)")
    parser.add_argument("--output", required=True, help="Output DuckDB path")
    args = parser.parse_args()

    download_chembl(args.version)
    copy_chembl_to_duckdb(args.version, os.path.join(args.output))
